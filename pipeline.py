import requests
from bs4 import BeautifulSoup
import pandas as pd
import sqlite3
from fastapi import FastAPI
import uvicorn

# ==================== EXTRACTION ====================
def extract_faculty_data():
    """Extract faculty data from DAIICT website"""
    print("Starting data extraction...")
    
    df = pd.DataFrame(columns=["Name", "Education", "Contact Number", "Mail-Id", "Area of Research"])
    
    pages = ['faculty', 'adjunct-faculty', 'adjunct-faculty-international', 'distinguished-professor', 'professor-practice']
    
    for page_type in pages:
        url = f'https://www.daiict.ac.in/{page_type}'
        page = requests.get(url)
        soup = BeautifulSoup(page.content, "html.parser")
        faculty_information_soup = soup.find('div', class_="facultyInformation")
        faculty_detail = faculty_information_soup.find_all('div', class_='facultyDetails')
        
        for card in faculty_detail:
            row_name = card.find_all('h3')
            row_ed = card.find_all('div', class_='facultyEducation')
            row_num = card.find_all('span', class_='facultyNumber')
            row_mail = card.find_all('span', class_='facultyemail')
            row_sp = card.find_all('div', class_='areaSpecialization')
            
            name = [nam.text.strip() for nam in row_name]
            edu = [ed.text.strip() for ed in row_ed]
            numb = [num.text.strip() for num in row_num]
            mail = [email.text.strip() for email in row_mail]
            spec = [special.text.strip() for special in row_sp]
            
            length = len(df)
            df.loc[length] = [name, edu, numb, mail, spec]
    
    print(f" Extracted {len(df)} faculty records")
    return df

# ==================== CLEANING ====================
def clean_data(df):
    """Clean the extracted data"""
    print("Starting data cleaning...")
    
    df_clean = df.copy()
    
    # Convert all values to string first (cells contain lists)
    df_clean = df_clean.map(str)
    
    # Remove brackets and quotes
    df_clean = df_clean.map(
        lambda x: x.strip().strip("[]'") if isinstance(x, str) else x
    )
    
    # Convert email encoding
    df_clean["Mail-Id"] = (
        df_clean["Mail-Id"]
        .str.replace("[at]", "@", regex=False)
        .str.replace("[dot]", ".", regex=False)
    )
    
    print(" Data cleaned successfully")
    return df_clean



# ==================== LOADING ====================
def load_to_database(df, db_name="data_one.db", table_name="faculty3"):
    """Load cleaned data into SQLite database with proper primary key"""
    
    print(f"Loading data to {db_name}...")

    conn = sqlite3.connect(db_name)
    cur = conn.cursor()

    # Step 1: Create table manually with primary key
    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS {table_name} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            Name TEXT,
            Education TEXT,
            "Contact Number" TEXT,
            "Mail-Id" TEXT,
            "Area of Research" TEXT
        )
    """)

    # Step 2: Clear existing data (optional but recommended for pipeline reruns)
    cur.execute(f"DELETE FROM {table_name}")

    conn.commit()

    # Step 3: Insert dataframe rows (append only)
    df.to_sql(name=table_name, con=conn, if_exists='append', index=False)

    conn.close()

    print(f" Data loaded to {db_name} in table '{table_name}' with primary key.")


# ==================== API SETUP ====================
app = FastAPI()

@app.get("/")
def get_all_rows():
    conn = sqlite3.connect("data_one.db")
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT * FROM faculty3")
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]

@app.get("/faculty/searchese")
def search_faculty(q: str):
    conn = sqlite3.connect("data_one.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM faculty3 WHERE name LIKE ?",
        (f"%{q}%",)
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# ==================== MAIN PIPELINE ====================
def run_pipeline():
    """Run the complete data pipeline"""
    print("\n" + "="*50)
    print("STARTING DATA PIPELINE")
    print("="*50 + "\n")
    
    # Extract
    extracted_df = extract_faculty_data()
    
    # Clean
    cleaned_df = clean_data(extracted_df)
    
    # Load
    load_to_database(cleaned_df)
    
    print("\n" + "="*50)
    print("PIPELINE COMPLETED SUCCESSFULLY!")
    print("="*50 + "\n")

if __name__ == "__main__":
    import sys
    import uvicorn

    if len(sys.argv) > 1 and sys.argv[1] == "api":
        print(" Starting FastAPI server...")
        uvicorn.run(
            "pipeline:app",     # IMPORTANT: string reference
            host="127.0.0.1",
            port=8000,
            reload=True     # auto-restart on code change
        )
    else:
        print(" Running data pipeline...")
        run_pipeline()

