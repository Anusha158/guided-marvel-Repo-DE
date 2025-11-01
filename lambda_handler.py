import pandas as pd
import requests, re, boto3, os, logging
		 
from bs4 import BeautifulSoup
from io import StringIO

# Set up logger
logger = logging.getLogger()
logger.setLevel(logging.INFO)

OMDB_API_KEY = ""  # Replace with your OMDB API key
S3_BUCKET_NAME = "movie-aws-prac-bucket"  # Replace with your S3 bucket

def scrape_marvel_movies():
    url = "https://en.wikipedia.org/wiki/List_of_Marvel_Cinematic_Universe_films"
    headers = {'User-Agent': 'Mozilla/5.0'}
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.content, 'html.parser')
    tables = soup.find_all('table', class_='wikitable')
    
    all_data = []
    for i, table in enumerate(tables[:7]):
        columns = ['film', 'release_date', 'director', 'writer', 'producer', "status"]
        rows = []
        for tr in table.find_all('tr')[1:]:
            cols = [td.get_text(strip=True) for td in tr.find_all(['td', 'th'])]
            while len(cols) < len(columns):
                cols.append(None)
            rows.append(cols[:len(columns)])
		
        df = pd.DataFrame(rows, columns=columns)
        df['phase'] = f"Phase {i+1}"
        all_data.append(df)
	
    return pd.concat(all_data, ignore_index=True)

# Step 2: Clean Movie Data
def clean_movie_data(movies_df):
    movies_df['producer'] = movies_df['producer'].fillna(method='ffill')
    movies_df['status'] = movies_df['status'].fillna(method='ffill')
    
    def remove_references(text):
        return re.sub(r'\s*\[\s*\d+\s*\]', '', text)
    
    movies_df_cleaned = movies_df.applymap(lambda cell: remove_references(cell) if isinstance(cell, str) else cell)
    
    movies_df_cleaned['release_date'] = pd.to_datetime(
        movies_df_cleaned['release_date'].str.extract(r'\((.*?)\)')[0], errors='coerce'
    )
    movies_df_cleaned['release_date'] = movies_df_cleaned['release_date'].dt.strftime('%Y-%m-%d')
    
    return movies_df_cleaned

def fetch_omdb_data(film_name):
    url = f"http://www.omdbapi.com/?t={film_name}&apikey={OMDB_API_KEY}"
    try:
        r = requests.get(url)
        return r.json() if r.status_code == 200 else {"Title": film_name, "Error": "Not found"}
    except Exception as e:
        return {"Title": film_name, "Error": str(e)}

def scrape_characters_data():
    url = "https://en.wikipedia.org/wiki/List_of_Marvel_Cinematic_Universe_films"
    headers = {'User-Agent': 'Mozilla/5.0'}                                       
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.content, 'html.parser')
    table = None
    
    for tbl in soup.find_all('table', class_='wikitable'):
        caption = tbl.find('caption')
        if caption and "Recurring cast and characters of Marvel Cinematic Universe films" in caption.get_text():
            table = tbl
            break

    if table:
        headers = [th.get_text(strip=True) for th in table.find_all('tr')[0].find_all('th')]
        rows = []
        
        for tr in table.find_all('tr')[1:]:
            row = []
            for td in tr.find_all(['th', 'td']):
                colspan = td.get('colspan')
                if colspan:
                    colspan = int(colspan)
                    row.extend([td.get_text(separator=" ", strip=True)] * colspan)
                else:
                    row.append(td.get_text(separator=" ", strip=True))

            while len(row) < len(headers):
                row.append(None)

            if len(row) > len(headers):
                row = row[:len(headers)]  # Truncate to match header length
            
            rows.append(row)

        return pd.DataFrame(rows, columns=headers)
    else:
        print("Table with specified caption not found.")
        return pd.DataFrame()

def upload_to_s3(df, file_name):
    s3 = boto3.client('s3')
    csv_buffer = StringIO()
    df.to_csv(csv_buffer, index=False)
    s3.put_object(Bucket=S3_BUCKET_NAME, Key=file_name, Body=csv_buffer.getvalue())

def lambda_handler(event, context):
    logger.info("Starting MCU ETL Pipeline")
    movies_df = clean_movie_data(scrape_marvel_movies())
    omdb_df = pd.DataFrame([fetch_omdb_data(film) for film in movies_df['film']])
    characters_df = scrape_characters_data()
    
    upload_to_s3(movies_df, 'data/movies.csv')
    upload_to_s3(omdb_df, 'data/omdb.csv')
    upload_to_s3(characters_df, 'data/characters.csv')
    
    return {"statusCode": 200, "body": "Data uploaded successfully!"}
