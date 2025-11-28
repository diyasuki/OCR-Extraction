import multiprocessing
import numpy as np
import argparse
import cv2
import imutils
from PIL import Image
import PIL.Image
import ast
from pytesseract import image_to_string
import pytesseract
import re
import configparser
import json
import shutil
import os,  os.path
import mysql.connector
import base64
import glob
from datetime import date
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from img2table.document import PDF
from img2table.document import Image
from img2table.ocr import TesseractOCR
import csv
from pdf2image import convert_from_path
from sqlalchemy import create_engine
import sqlite3
from pdfquery import PDFQuery
import xml.etree.ElementTree as ET
from img2table.ocr import EasyOCR
from img2table.ocr import PaddleOCR
from easyocr import Reader
import easyocr
import pymssql
import fitz
from deskew import determine_skew
from paddleocr import PaddleOCR
fieldocr = PaddleOCR(lang='en')
ocr = TesseractOCR(n_threads=1, lang="eng",psm=6)
ocr = EasyOCR(lang=["en"])
ocr = PaddleOCR(lang="en") # Specify the language
#ocr = EasyOCR(lang=["en"])
server = 'transrpatest.database.windows.net'
user = 'RPA_UAT'
password = 'input##Pass95891'
database = 'MCA_Files'
conn_sql = pymssql.connect(server, user, password, database)
reader = Reader(['en'])
engine = create_engine(f'mssql+pymssql://{user}:{password}@{server}/{database}')
FIELDS1="{"
dpi = 300 # Desired resolution
zoom = dpi / 72 # Zoom factor, standard: 72 dpi
magnify = fitz.Matrix(zoom, zoom) # Magnifies in x and y directions
config = configparser.ConfigParser()
table_runs=[]
fields_detected=[]
table_blob=[]
CIN=""
PAN=""
COMPANY=""
EMAILS=""
PHONE=""
COMPANYSHARE=""
FINANCIALFROM=""
FINANCIALTO=""
AGM=""
TYPEOF=""
CATEGORYOF=""
SUBCATEGORYOF=""
DATEOFAGM = ""
DUEDATE = ""
EXTENSIONOFAGM = ""
BUSINESSACTIVITIES = ""
NOOFCLASSES = ""
UNCLASSIFIEDSHARES = ""
CDORDIGITAL = ""
SEPARATESHEET = ""
PREVIOUSAGM = ""
REGISTRATIONTRANSFER = ""
TYPEOFTRANSFER = ""
NOOFSHARES = ""
AMOUNTPERSHARE = ""
LEDGERFOLIO = ""
TRANSFERORNAME = ""
TRANSFEREENAME = ""
TURNOVER = ""
NETWORTH = ""
NOOFPROMOTERS = ""
NOOFOTHERS = ""
NOOFSHAREHOLDERS = ""
NOOFMEETINGSHELD = ""
COMPLIANCEDISCLOSER = ""
DINOFDIRECTOR = ""
TABLELIST = []
AOC4_DATAFRAME=pd.DataFrame()


class Deskewer:
    def __init__(self, image_path):
        self.image_path = image_path
        self.image = self._load_image()
        self.angle = None
    
    def _load_image(self):
        image = cv2.imread(self.image_path, cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError(" ")
        return image
    
    def calculate_skew_angle(self):
        self.angle = determine_skew(self.image)
        return self.angle
    
    def rotate_image(self):
        if self.angle is None:
            raise ValueError(" .")
        
        (h, w) = self.image.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, self.angle, 1.0)
        rotated = cv2.warpAffine(self.image, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        return rotated
    
    def save_corrected_image(self, output_path):
        corrected_image = self.rotate_image()
        cv2.imwrite(output_path, corrected_image)
        print(f": {output_path}")
    
    def display_images(self):
        corrected_image = self.rotate_image()
        fig, axes = plt.subplots(1, 2, figsize=(10, 5))
        axes[0].imshow(self.image, cmap='gray')
        axes[0].set_title('Original Image')
        axes[1].imshow(corrected_image, cmap='gray')
        axes[1].set_title('Corrected Image')
        plt.show()


def enhance_image(enh_img):
    deskewer = Deskewer(enh_img)
    angle = deskewer.calculate_skew_angle()
    print(f"Angle: {angle:.2f} derece")
    deskewer.save_corrected_image("Deskwed.png")
    #deskewer.display_images()

    desk_img = cv2.imread("Deskwed.png",0)
    #img_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    desk_img_gray = desk_img
    desk_img_gray = cv2.bitwise_not(desk_img_gray)

    desk_thresh = cv2.threshold(desk_img_gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
    desk_coords = np.column_stack(np.where(desk_thresh > 0))
    desk_angle = cv2.minAreaRect(desk_coords)[-1] 
        
    if (desk_angle < 0 and desk_angle >= -10):
        desk_angle = -desk_angle #this was intended to undo skew for values in [-10, 0) by simply rotating using the opposite sign
    else:
        desk_angle = (90 + desk_angle)/2  
        
    (h, w) = desk_img.shape[:2]
    center = (w // 2, h // 2)

    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    deskewed = cv2.warpAffine(desk_img, M, (w, h), flags = cv2.INTER_CUBIC, borderMode = cv2.BORDER_REPLICATE)
    desk_img=deskewed
    plotting = plt.imshow(desk_img, cmap='gray')
    desk_img.shape

    plotting = plt.imshow(desk_img, cmap='gray')
    # plt.show()
    thresh, img_bin = cv2.threshold(desk_img, 128,255,cv2.THRESH_BINARY|cv2.THRESH_OTSU)

    #inverting the image
    img_bin = 255 - img_bin
    cv2.imwrite(enh_img,img_bin)

def check_table_exists_info_schema(server, user, password, database, table_name, schema_name='dbo'):
    
    try:
        with pymssql.connect(server=server, user=user, password=password, database=database) as conn:
            with conn.cursor() as cursor:
                query = f"SELECT OBJECT_ID(N'{schema_name}.{table_name}', N'U')"
                cursor.execute(query)
                result = cursor.fetchone()
                if result[0] is not None:
                    return True
                else:
                    return False
                #return result is not None
    except pymssql.Error as e:
        print(f"Error connecting to database or executing query: {e}")
        return False
def delete_fromtable(table_name):
    conn = pymssql.connect(server, user, password, database)
    cursor = conn.cursor()

    # Example 1: Delete a specific row based on a condition
    # Replace 'id_column' and 'value_to_delete' with your actual column and value
    delete_query_specific = f"DELETE FROM {table_name} WHERE CIN = %s"
    cursor.execute(delete_query_specific, (CIN,)) # Deleting row where id_column is 1
    print(f"Deleted {cursor.rowcount} row(s) based on specific condition.")

    # Example 2: Delete multiple rows based on another condition
   

    # Example 3: Delete all rows from the table (USE WITH EXTREME CAUTION)
    # Uncomment the following lines if you intend to delete all data
    # delete_all_query = f"DELETE FROM {table_name}"
    # cursor.execute(delete_all_query)
    # print(f"Deleted all {cursor.rowcount} rows from the table.")

    # Commit the changes to the database
    conn.commit()

def get_table_columns(conn, table_name):
    cursor = conn.cursor()
    cursor.execute(f"SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = '{table_name}'")
    columns = [row[0] for row in cursor.fetchall()]
    return columns
def add_missing_columns(conn, table_name, df_tb_append_columns):
    existing_columns = get_table_columns(conn, table_name)
    df_columns = df_tb_append_columns.columns.tolist()
    cursor = conn.cursor()

    for col in df_columns:
        if col not in existing_columns:
            # Determine appropriate SQL data type based on DataFrame column dtype
            # This is a simplified example, you might need more sophisticated type mapping
            sql_type = 'NVARCHAR(MAX)' # Default for unhandled types

            alter_query = f"ALTER TABLE [{table_name}] ADD {col} {sql_type}"
            cursor.execute(alter_query)
            conn.commit() # Commit after each ALTER TABLE
            print(f"Added column: {col} to {table_name}")

def append_dataframe_to_sql_with_column_check(table_name, df_tb_append):
    # Establish connection using pymssql
    global conn_sql
    global user,password,server,database
    conn = pymssql.connect(server, user, password, database)
    cursor = conn.cursor()
    engine = create_engine(f'mssql+pymssql://{user}:{password}@{server}/{database}')
    if check_table_exists_info_schema(server,user,password,database,table_name):
        
    #conn = conn_sql
    # Add missing columns if any
    

        add_missing_columns(conn, table_name, df_tb_append)
        # Convert pymssql connection to SQLAlchemy engine for to_sql
        ##delete_fromtable(table_name)
        ##df_tb_append.to_sql(name=table_name, con=engine, if_exists='append', index=False)
        df_tb_append.to_csv("./Output/Table_{}.csv" .format(table_name), index=False)
        print(f"Table appended with name {table_name}")
        
    else:
        ##df_tb_append.to_sql(name=table_name, con=engine, if_exists='append', index=False)
        ##df_tb_append.to_csv("./Output/Table_{}.csv" .format(table_name), index=False)
        print(f"Table Created with name {table_name}")
    #del_duplicate_rows(conn,table_name)
    engine.dispose()
    conn.close()

def create_view_sql1():
    global user,password,server,database,CIN
    conn = pymssql.connect(server=server, user=user, password=password, database=database)
    cursor = conn.cursor()
    common_column = 'CIN'
    view_name = template_name + "_CIN_VIEW"
#    if table!='Fields':
#             select_statements.append(f"[{table}] ON Fields.CIN = [{table}].CIN")

#     union_query = " JOIN ".join(select_statements)
#     create_view_sql = f"CREATE VIEW {view_name} AS {union_query} ;"
#     print(create_view_sql)
    # Get all table names in the database
    cursor.execute("SELECT TABLE_SCHEMA, TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE'")
    tables = cursor.fetchall()

    if not tables:
        print("No tables found to create a view.")
    else:
        # Construct the UNION ALL query for the view
        union_queries = []
        for schema, table_name in tables:
            # Check if the common column exists in the current table
            cursor.execute(f"SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = '{schema}' AND TABLE_NAME = '{table_name}' AND COLUMN_NAME = '{common_column}'")
            if cursor.fetchone():
                union_queries.append(f"SELECT [{table_name}] AS SourceTable, {common_column} FROM [{schema}.{table_name}]")
            else:
                print(f"Warning: Table {schema}.{table_name} does not contain column '{common_column}'. Skipping.")

        if union_queries:
            view_sql = f"CREATE VIEW MGT_CIN_VIEW AS { ' UNION ALL '.join(union_queries) }"
            cursor.execute(view_sql)
            conn.commit()
            print(f"View created successfully.")
        else:
            print("No tables found with the specified common column to create a view.")

    
def append_dataframe_to_sqlite(df3, dbname, table_name):
    """
    Appends a DataFrame to an SQLite table, creating the table if it doesn't exist.
    If the table exists, it adds missing columns and then appends the data.
    """
    global conn_sql
    print(conn_sql)
    global engine
    conn = sqlite3.connect(dbname + '.db')
    conn = conn_sql
    cursor = conn.cursor()

    # 1. Check if the table exists
    cursor.execute(f"SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE ='BASE TABLE' AND TABLE_NAME = '{table_name}';")
    table_exists = cursor.fetchone() is not None

    if table_exists:
        # Get existing column names from the table
        #print('For the Table : '+ table_name)
        # cursor.execute(f"PRAGMA table_info('{table_name}');")
        # existing_columns_info = cursor.fetchall()
        # existing_column_names = [col_info[1] for col_info in existing_columns_info]
        
        # Add missing columns to the existing table
        for col in df3.columns:
            column_type = 'VARCHAR(500)'
            check_column_sql = f"""SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID(N'{table_name}') AND name = N'{col}';"""
            cursor.execute(check_column_sql)
            column_exists = cursor.fetchone()
            if not column_exists:
                # Add the column if it does not exist
                add_column_sql = f"""
                ALTER TABLE {table_name}
                ADD {col} {column_type};
                """
                cursor.execute(add_column_sql)
                
            # if col not in existing_column_names:
            #     # Determine a suitable SQLite data type (simplified for this example)
            #     # In a real application, you might infer types more robustly
            #     sql_type = "TEXT"
                
            #     try:
            #         cursor.execute(f"ALTER TABLE '{table_name}' ADD COLUMN '{col}' {sql_type};")
            #         print(f"Added column '{col}' to table '{table_name}'.")
            #     except sqlite3.OperationalError as e:
            #         print(f"Could not add column '{col}': {e}")

        # Filter DataFrame to only include columns present in the database table
        # This handles cases where the DataFrame has columns not intended for the DB
        #df_to_append = df3[[col for col in df3.columns if col in existing_column_names or col in df3.columns]]
        # The above line ensures that if a column was just added, it's included,
        # but if the DataFrame has columns that we chose NOT to add, they are excluded.

    else:
        # If table doesn't exist, append the entire DataFrame
        df_to_append = df3

    # Append the DataFrame to the SQLite table
    #print(df_to_append)
    df_to_append.to_sql(table_name, engine, if_exists='append', index=False)
    conn.commit()
    
    conn.close()
    print('Table Details Added')
    #del_duplicate_rows(dbname + '.db',table_name)
def del_duplicate_rows(conn,table_name):
    global conn_sql
    # try:
    # conn = conn_sql
    cursor = conn.cursor()
    cursor.execute(f"SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = '{table_name}'")
    columns = [row[0] for row in cursor.fetchall()]
    column_list_str = ', '.join(columns)
    delete_query = f"""
    WITH CTE AS (
        SELECT
            *,
            ROW_NUMBER() OVER (PARTITION BY {column_list_str} ORDER BY (SELECT NULL)) AS RowNum
        FROM
            [{table_name}]
    )
    DELETE FROM CTE
    WHERE RowNum > 1;
    """

    cursor.execute(delete_query)
    conn.commit()
    print(f"Duplicate rows deleted from '{table_name}'.")

    # except pymssql.Error as e:
    #     print(f"Error: {e}")
    #     if conn:
    #         conn.rollback() # Rollback changes in case of error
    # finally:
    #     if conn:
    #         conn.close()
def delete_duplicate_rows(database_file, table_name):
    """
    Deletes duplicate rows from a specified SQLite table based on all columns,
    keeping the row with the minimum ROWID (or primary key).
    """
    global conn_sql
    conn = None
    try:
        conn = sqlite3.connect(database_file)
        
        
        conn = conn_sql
        cursor = conn.cursor()

        # Get all column names for the table
        cursor.execute(f"PRAGMA table_info('{table_name}');")
        columns_info = cursor.fetchall()
        column_names = [col[1] for col in columns_info]

        # Construct the GROUP BY clause for all columns
        group_by_columns = ', '.join(column_names)

        # SQL query to delete duplicate rows, keeping the one with the lowest ROWID
        # This assumes ROWID exists and is used for identifying unique rows.
        # If you have a specific primary key, replace 'ROWID' with its name.
        delete_query = f"""
        DELETE FROM '{table_name}'
        WHERE ROWID NOT IN (
            SELECT MIN(ROWID)
            FROM '{table_name}'
            GROUP BY {group_by_columns}
        );
        """
        print(delete_query)
        cursor.execute(delete_query)
        conn.commit()
        print(f"Duplicate rows deleted from table '{table_name}'.")

    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
    finally:
        if conn:
            conn.close()


def truncate_column_names(df_delete, max_length):
    """
    Truncates column names in a DataFrame to a specified maximum length.
    If a column name is longer than max_length, it will be truncated.
    """
    new_columns = []
    colinc=0
    add_tableno = 'No'
    lastcol = ""
    colscount = 0
    cls = 0
    for col in df_delete.columns:
        #print(col)
        colscount+=1
        
        if col is not None and col !='NaN':
            if len(str(col)) > max_length:
                col2 = col[:max_length]
                print(col2)
                if 'NumberofMeetingswhichdirector' in [col]:
                    col2=col.replace('NumberofMeetingswhichdirector','') 
                    add_tableno='Yes'
                colcnt = 0
                for col3 in new_columns:
                    if col3 is not None and col2 is not None:
                        if col2 in col3:
                            colcnt+=1
                if colcnt > 0:
                    col2 = col2 + str(colcnt)
                
                if 'Classofshares' in col2:
                    if cls == 0:
                        new_columns.append('Classofshares')
                    else:
                        new_columns.append('Classofshares' + str(cls))
                    cls+=1
                else:
                    new_columns.append(col2.replace('\n',''))
                #new_columns[col]=re.sub(r'[^a-zA-Z0-9]', '', new_columns[col]) 
                lastcol = col2.replace('\n','')
                
            else:
                col2 = str(col)
                if 'NumberofMeetingswhichdirector' in str(col):
                    col2=col.replace('NumberofMeetingswhichdirector','') 
                    add_tableno='Yes'
                colcnt = 0
                for col3 in new_columns:
                    if col3 is not None and col2 is not None:
                        if col2 in col3:
                            colcnt+=1
                if colcnt > 0:
                    col2 = col2 + str(colcnt)
                if 'Classofshares' in col2:
                    if cls == 0:
                        new_columns.append('Classofshares')
                    else:
                        new_columns.append('Classofshares' + str(cls))
                    cls+=1
                else:
                    new_columns.append(col2.replace('\n',''))
                #new_columns[col]=re.sub(r'[^a-zA-Z0-9]', '', new_columns[col]) 
                lastcol = col2.replace('\n','')
        else:   
            new_columns.append('NoName' + str(colscount))
            #new_columns[col]=re.sub(r'[^a-zA-Z0-9]', '', new_columns[col]) 
            lastcol = 'NoName' + str(colscount)
    print(lastcol)
    for i in range(len(new_columns)):
        if new_columns[i]==lastcol and add_tableno=='Yes':
            new_columns[i]='AttendedAGM'
    
    df_delete.columns = new_columns
    print(df_delete)
    return df_delete

def returntop(val1,ocr_data_search):
    #print('Searching below for : ' + val1)
    # word="" 
    srch_value_found=0
    val1 = replace_characters(val1)
    # for i in range(len(ocr_data_search['text'])):   
    #     j1=i     
    #     if srch_value_found == 0:
    #         if replace_characters(ocr_data_search['text'][i].lower())  == val1.lower():
    #             word = replace_characters(ocr_data_search['text'][j1])
    #             srch_value_found= int(ocr_data_search['top'][j1])
                
    #         elif replace_characters(ocr_data_search['text'][i].lower())== val1.split(' ')[0].lower():
    #             for tofnd in val1.split(' '):
    #                 if j1 ==i:
    #                     word = replace_characters(ocr_data_search['text'][j1])

    #                 else:
    #                     if j1 < len(ocr_data_search['text']):
    #                         word =  word + " " + replace_characters(ocr_data_search['text'][j1])
                            
    #                         srch_value_found= int(ocr_data_search['top'][j1])
    #                 j1=j1+1
    found_start = ""
    word = ""
    for tb_i in range(len(ocr_data_search['text'])): 
        j1=tb_i
        j2=tb_i                 
        
        word1=""
        #print(search_term1)
        val_tosearch=replace_characters(ocr_data_search['text'][tb_i].split(' ')[0].lower())
        if val1 != '':                        
            if val1.split(' ')[0].lower() == val_tosearch and found_start=="":
                for tofnd in val1.split(' '):
                    #print(tofnd)                            
                    if j1==tb_i:
                        word = ocr_data_search['text'][j1]
                    else:
                        if j1 < len(ocr_data_search['text']):
                            word = word + " " + ocr_data_search['text'][j1]
                    word = replace_characters(word)

                    j1=j1+1
                #print(word)
                if val1.lower() == word.lower():
                    srch_value_found= int(ocr_data_search['top'][j1])
                    found_start ='Yes'
                    #print (str(srch_value_found) + ' - ' + val1 + ' - ' + word)
    #print(str(srch_value_found))
    return int(srch_value_found)
    

def identify_selected_radio_button(image_path_radio,nm):
    img_radio = cv2.imread(image_path_radio)
    identified= img_radio
    gray = cv2.cvtColor(img_radio, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (9, 9), 2)

    # Detect circles (potential radio buttons)
    circles = cv2.HoughCircles(blurred, cv2.HOUGH_GRADIENT, dp=1, minDist=20,
                               param1=50, param2=30, minRadius=5, maxRadius=20)

    if circles is not None:
        circles = np.uint16(np.around(circles))
        for i in circles[0, :]:
            # Extract a region of interest around the potential radio button
            x, y, r = i[0], i[1], i[2]
            roi = img_radio[y - r:y + r, x - r:x + r]

            # Analyze the ROI to determine if it's selected
            # This is where the core logic for identifying "selected" goes.
            # For example, check for a filled-in center, a specific color, etc.
            # This part would be highly dependent on the visual style of your radio buttons.

            # Example: Simple check for a dark center (assuming selected is filled)
            # This is a very basic example and might not work for all cases.
            center_region = roi[r - int(r*0.3):r + int(r*0.3), r - int(r*0.3):r + int(r*0.3)]
            if center_region.size > 0 and np.mean(center_region) < 100: # Assuming dark center means selected
                print(f"Selected radio button found at: x={x}, y={y}, radius={r}")
                identified=img_radio[y - (r*2):y + (r*2), x - (r*10):x + (r*10)]
                #cv2.imwrite(nm+'actual.jpg',identified1)
                #identified =  img_radio[y - (r*5):y + (r*10), x - (r*5):x + (r*10)]
                
                cv2.imwrite(nm+'.jpg',identified)
                #cv2.circle(img, (x, y), r, (0, 255, 0), 2) # Mark selected in green
                
    return identified
            


def altables(img_path,engine):
    global CIN
    doc = PDF(img_path)
    extracted_tables = doc.extract_tables(ocr=ocr,
                            implicit_rows=False,
                            implicit_columns=True,
                            borderless_tables=False,
                            min_confidence=50)
    #doc.to_xlsx("./Output/" + name_without_extension + ".xlsx", extracted_tables)
    table_count = 1
    for page_number, tables_on_page in extracted_tables.items():
        for table in tables_on_page:
            # Check if img2table found a title
            table_name=""
            if table.title:
                table_name = table.title
                table_name = ''.join(char for char in table_name if char.isalnum())
                table_name= table_name
                #print(table_name)
                if len(table_name) > 120:
                    table_name = table_name[:120]
            
            else:
                # Generate a name based on the table's position
                
                table_name = f"Table {table_count} (Page {page_number + 1})"
            
            # Store the table with its assigned name
            df1 = table.df
            df1.insert(0,'CIN',CIN) 
            df1.insert(1,"ScanDate",str(date.today()))
            #df1=truncate_column_names(df1,120)
            
            #df1.to_sql(table_name, con=engine, if_exists='replace', index=False)
            table_count += 1

def create_view(dbname):
    global conn_sql
    conn = sqlite3.connect(dbname + '.db')
    conn = conn_sql
    cursor1 = conn.cursor()
    cursor1.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [table[0] for table in cursor1.fetchall()]
    view_name = "CIN_MGT_VIEW"
    select_statements = []
    select_statements.append("SELECT * FROM Fields")
    for table in tables:
        # You'll need to adapt this to the actual columns you want to select
        # and handle potential column name conflicts or missing columns.
        if table!='Fields':
            select_statements.append(f"[{table}] ON Fields.CIN = [{table}].CIN")

    union_query = " JOIN ".join(select_statements)
    create_view_sql = f"CREATE VIEW {view_name} AS {union_query} ;"
    print(create_view_sql)
        # Note: For UNION ALL, you'd need careful column matching or aliasing
        # create_view_sql = f"CREATE VIEW {view_name} AS {' UNION ALL '.join(select_statements)};"
    drop_view_query = f"DROP VIEW IF EXISTS {view_name};"
    try:
        cursor1.execute(drop_view_query)
        conn.commit()
    except:
        pass
    try:
        cursor1.execute(create_view_sql)
        conn.commit()
        print(f"View '{view_name}' created successfully.")
    except sqlite3.Error as e:
        print(f"Error creating view: {e}")
    finally:
        conn.close()
        

def table_extract(image,tb_name,engine,original_name,rowstodelete,column_data):
    global CIN
    global TABLELIST
    #file_bytes = np.asarray(bytearray(imaged.read()), dtype=np.uint8)
    #img = cv2.imdecode(file_bytes, 0)
    
    # thresholding the image to a binary image
    #gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray=image
# Convert the image to an 8-bit unsigned integer type
    gray = np.uint8(gray * 255)
    
    # Apply histogram equalization to the image
    gray = cv2.equalizeHist(gray)
    
# Apply binarization to the image
    thresh,img_bin = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU) 
# Perform erosion and dilation to remove noise
    kernel = np.ones((2,2), np.uint8)
    img_bin = cv2.erode(img_bin, kernel, iterations=1)
    img_bin = cv2.dilate(img_bin, kernel, iterations=1)
    #thresh,img_bin = cv2.threshold(img,128,255,cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    
    # inverting the image 
    img_bin = 255-img_bin
    
    # countcol(width) of kernel as 100th of total width
    kernel_len = np.array(image).shape[1]//100
    # Defining a vertical kernel to detect all vertical lines of image 
    ver_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, kernel_len))
    # Defining a horizontal kernel to detect all horizontal lines of image
    hor_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (kernel_len, 1))
    # A kernel of 2x2
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    
    # Use vertical kernel to detect and save the vertical lines in a jpg
    image_1 = cv2.erode(img_bin, ver_kernel, iterations=3)
    vertical_lines = cv2.dilate(image_1, ver_kernel, iterations=3)
    
    # Use horizontal kernel to detect and save the horizontal lines in a jpg
    image_2 = cv2.erode(img_bin, hor_kernel, iterations=3)
    horizontal_lines = cv2.dilate(image_2, hor_kernel, iterations=3)
    
    # Combine horizontal and vertical lines in a new third image, with both having same weight.
    img_vh = cv2.addWeighted(vertical_lines, 0.5, horizontal_lines, 0.5, 0.0)
    # Eroding and thesholding the image
    img_vh = cv2.erode(~img_vh, kernel, iterations=2)
    thresh, img_vh = cv2.threshold(img_vh,128,255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    bitxor = cv2.bitwise_xor(image,img_vh)
    bitnot = cv2.bitwise_not(bitxor)
    #cv2.imwrite('ForContor.jpg',img_vh)
    # Detect contours for following box detection
    contours, hierarchy = cv2.findContours(img_vh, cv2.RETR_TREE, cv2.CHAIN_APPROX_TC89_L1)
    #@st.cache(suppress_st_warning=True)
    
    
    # Sort all the contours by top to bottom.
    contours, boundingBoxes = sort_contours(contours, method="top-to-bottom")
    
    # Creating a list of heights for all detected boxes
    heights = [boundingBoxes[i][3] for i in range(len(boundingBoxes))]
    
    # Get mean of heights
    mean = np.mean(heights)
    
    # Create list box to store all boxes in  
    box = []
    # Get position (x,y), width and height for every contour and show the contour on image
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        if (h<5000):
            image = cv2.rectangle(image,(x,y),(x+w,y+h),(0,255,0),2)
            box.append([x,y,w,h])
    
    # Creating two lists to define row and column in which cell is located
    row=[]
    column=[]
    j=0
    
    # Sorting the boxes to their respective row and column
    for i in range(len(box)):    
        
        if(i==0):
            column.append(box[i])
            previous=box[i]    

        else:
            if(box[i][1]<=previous[1]+mean/2):
                column.append(box[i])
                previous=box[i]            

                if(i==len(box)-1):
                    row.append(column)        

            else:
                row.append(column)
                column=[]
                previous = box[i]
                column.append(box[i])
                
    # calculating maximum number of cells
    countcol = 0
    for i in range(len(row)):
        countcol = len(row[i])
        if countcol > countcol:
            countcol = countcol
    
    # Retrieving the center of each column
    center = [int(row[i][j][0]+row[i][j][2]/2) for j in range(len(row[i])) if row[0]]
    center=np.array(center)
    center.sort()
    
    finalboxes = []
    for i in range(len(row)):
        lis=[]
        for k in range(countcol):
            lis.append([])
        for j in range(len(row[i])):
            diff = abs(center-(row[i][j][0]+row[i][j][2]/4))
            minimum = min(diff)
            indexing = list(diff).index(minimum)
            lis[indexing].append(row[i][j])
        finalboxes.append(lis)
    
    # Optical character recognition (ORC) tool to recognise and read text embedded in images 
    pytesseract.pytesseract.tesseract_cmd = r'C:/Users/cchalap/AppData/Local/Programs/Tesseract-OCR/tesseract.exe'
    
    # from every single image-based cell/box the strings are extracted via pytesseract and stored in a list
    outer1=[]
    outer=[]
    img_count = 0
    for i in range(len(finalboxes)):
        for j in range(len(finalboxes[i])):
            inner=''
            inner1=''
            if(len(finalboxes[i][j])==0):
                outer.append(' ')
            else:
                for k in range(len(finalboxes[i][j])):
                    y,x,w,h = finalboxes[i][j][k][0],finalboxes[i][j][k][1], finalboxes[i][j][k][2],finalboxes[i][j][k][3]
                    finalimg = bitnot[x:x+h, y:y+w]
                    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 1))
                    border = cv2.copyMakeBorder(finalimg,2,2,2,2, cv2.BORDER_CONSTANT,value=[255,255])
                    resizing = cv2.resize(border, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
                    dilation = cv2.dilate(resizing, kernel,iterations=1)
                    erosion = cv2.erode(dilation, kernel,iterations=2)
                    img_to = cv2.resize(erosion,(0,0),fx=3,fy=3)
                    img_to = cv2.GaussianBlur(erosion,(11,11),0)
                    img_to = cv2.medianBlur(erosion,9)
                    out = pytesseract.image_to_string(img_to,lang='eng', config='--psm 6 --oem 3')
                    cv2.imwrite('./Files/File-'+str(i) +'-'+  str(j) + '-' + str(k)   + ".jpg",img_to)
                    
                    #print('./Files/File' + str(k) + ".jpg")
                    #
                    #reader = easyocr.Reader(['en'],gpu=False, detector='dbnet18')
                    result = ocr1.ocr(img_to, det=True, rec=True, cls=True)
                    #result = reader.readtext(img_to)
                    #print(erosion)
                    #print(out)
                    result1=""
                    for line in result:
                        for word_info in line:
                            bbox = word_info[0]
                            text = word_info[1][0]
                            score = word_info[1][1]
                            if result1 == "":
                                result1 = text
                            else :

                                result1 = result1 + ' ' + text
            
                    # for (bbox, text, prob) in result:
                    #     print(f"Detected Text: '{text}' (Confidence: {prob:.2f})")
                    #     if result1 == "":
                    #         result1 = text
                    #     else :

                    #         result1 = result1 + ' ' + text
                    #if(len(out)==0):
                    # out = pytesseract.image_to_string(erosion, config='--psm 6')
                        
                    inner = inner +" "+ result1
                    inner1=inner1+" "+ result1
                    
                outer.append(inner)
                outer1.append(inner1)
                
    
    arr = np.array(outer)
    #print(arr)
    indexlist = 0
    dataframe = pd.DataFrame(arr.reshape(len(row), countcol))
    df_row = 0
    special_chars_pattern = r'[^A-Za-z0-9_]'
    for col in dataframe.columns:
        dataframe[col] = dataframe[col].astype(str)
        dataframe[col] = np.where(dataframe[col].str.contains("\n"), dataframe[col].str[:-1], dataframe[col])
    #print(dataframe)
    
    ##new_header = dataframe.iloc[0].replace('\n','') #grab the first row for the header
    #df = df[1:] #take the data less the header row
    ##dataframe.columns = new_header #set the header row as the df header
    new_column_names = []
    tb_name= tb_name.replace(' ','').replace('(','')
    for cols in column_data:
        print(cols)
        if tb_name.lower() in cols.split(':')[0].lower():
            for v1 in cols.split(':')[1].split('##'):
                new_column_names.append(v1) 
                print(new_column_names)
            dataframe.columns = new_column_names
    
    ##dataframe=truncate_column_names(dataframe,120)
    #dataframe.insert(0,'CIN',CIN) 
    #dataframe.insert(1,"Date",str(date.today()))
    ##dataframe.columns = dataframe.columns.str.replace(r'[^a-zA-Z0-9_]', '', regex=True)
    #dataframe.iloc[:0] = dataframe.ilo[0:2].replace('\n','')
    new_header = dataframe.iloc[0].replace('\n','') #grab the first row for the header
    #df = df[1:] #take the data less the header row
    dataframe.columns = new_header #set the header row as the df header
    for df_row in range(rowstodelete):
        dataframe = dataframe.drop(index = df_row)
        print('deleted')
    #dataframe = dataframe[dataframe['0'].str.contains(['1','non-convertible','equity shares','total amount'])== False]
    #dataframe = dataframe[dataframe['Delete'].str.contains('No')]
    #dataframe = dataframe.drop('Delete',axis = 1)
    #    df_row = df_row+1
    
    #for row1 in range(df_row,0,-1):
    #    dataframe.drop[row1]
    
    
    ##dataframe = dataframe.loc[:, ~dataframe.columns.duplicated()]

    append_dataframe_to_sqlite(dataframe,original_name,tb_name +'_OCR')
    #dataframe.to_sql(tb_name+'_ocr', con=engine, if_exists='replace', index=False)
    
    TABLELIST.append({tb_name})
    
    print(dataframe)
    dataframe.to_csv("./Output/Table_{}.csv" .format(tb_name), index=False)

def convert_to_binary_data(filename):
    with open(filename, 'rb') as file:
        blob_data = file.read()
    return blob_data
def sort_contours(cnts, method="left-to-right"):
    # initialize the reverse flag and sort index
    reverse = False
    i = 0
    # handle if we need to sort in reverse
    if method == "right-to-left" or method == "bottom-to-top":
        reverse = True
    # handle if we are sorting against the y-coordinate rather than
    # the x-coordinate of the bounding box
    if method == "top-to-bottom" or method == "bottom-to-top":
        i = 1
    # construct the list of bounding boxes and sort them from top to
    # bottom
    boundingBoxes = [cv2.boundingRect(c) for c in cnts]
    (cnts, boundingBoxes) = zip(*sorted(zip(cnts, boundingBoxes),
    key=lambda b:b[1][i], reverse=reverse))
    # return the list of sorted contours and bounding boxes
    return (cnts, boundingBoxes)


def is_contour_bad(c):
	# approximate the contour
	peri = cv2.arcLength(c, True)
	approx = cv2.approxPolyDP(c, 0.02 * peri, True)
	# the contour is 'bad' if it is not a rectangle
	return not len(approx) == 4

def replace_characters(to_replace):
    to_replace=to_replace.replace('(','').replace(')','').replace('*','').replace('*','').replace("'","").replace("/","").replace(",","").replace(":","")
    return to_replace

def Extrat_Tables(table_data_extract,ocr_data_table,pages,repeating,name_without_extension1):
    global CIN
    global FIELDS1
    for search_term in table_data_extract:
        #print('Repeating : ' + repeating)
        #print(search_term)
        noofrows = int(search_term.split(':')[3])
        tableheight=0
        try:
            tableheight = int(search_term.split(':')[4])
        except:
            pass
        found_end = ""
        found_start =""
        if search_term.split(':')[2]!="":
            x1 =None
            x2=None
            y1=None
            y2=None
            search_inc = None
            search_page=search_term.split(':')[1]
            end_search=search_term.split(':')[2]
            search_term1 = search_term.split(':')[0]
            search_after = ""
            below_val = 0
            above_val = 0
            end_search_top=0
            below_trigger = 'No'
            above_trigger ='No'
            if '##' in search_term1:
                search_term1 = search_term.split(':')[0].split('##')[0]
                for val1 in search_term.split(':')[0].split('##')[1]:
                    if 'below' == val1.split('&&')[0]:
                        #print('Searching for below value : ' + val1.split('&&')[1].split('+')[0])
                        below_val= int(returntop(val1.split('&&')[1],ocr_data_table))  
                        below_trigger='Yes'  
                        #print(str(below_val))
                    if 'above' == val1.split('&&')[0]:
                        #print('Searching for above value : ' + val1.split('&&')[1].split('+')[0])
                        above_val= int(returntop(val1.split('&&')[1],ocr_data_table))
                        above_trigger='Yes'
            
            search_term1=replace_characters(search_term1)
            end_search=replace_characters(end_search)
            if ("@@" in search_term1):
                search_inc = float(search_term1.split('@@')[1])
                search_term1 = search_term1.split('@@')[0]                    
            else:
                search_inc = 0             
            for tb_i in range(len(ocr_data_table['text'])): 
                j1=tb_i
                j2=tb_i                 
                word = ""
                word1=""
                #print(search_term1)
                val_tosearch=replace_characters(ocr_data_table['text'][tb_i].lower())
                if search_term1 != '':                        
                    if val_tosearch== search_term1.split(' ')[0].lower() and found_start=="":
                        width = ocr_data_table['width'][tb_i]
                        for tofnd in search_term1.split(' '):
                            #print(tofnd)                            
                            if j1==tb_i:
                                word = ocr_data_table['text'][j1]
                            else:
                                if j1 < len(ocr_data_table['text']):
                                    word = word + " " + ocr_data_table['text'][j1]
                            word = replace_characters(word)
                            if search_term1.lower() in word.lower():
                                x1 = ocr_data_table['left'][tb_i]
                                y1= ocr_data_table['top'][tb_i]
                                height1 = ocr_data_table['height'][tb_i]
                                found_start='Yes'
                                start_page_top = y1 + height1
                                end_search_top=y1
                            j1=j1+1
                for end_search_value in end_search.split('##'):
                    if val_tosearch == end_search_value.split(' ')[0].lower() and found_end =="" and found_start=='Yes':
                        if search_term1!="" and found_start=="Yes" and ocr_data_table['top'][tb_i] > start_page_top :
                            
                            #print(str(len(end_search.split(' '))))
                            #print(end_search)
                            width = ocr_data_table['width'][tb_i]
                            for tofnd in end_search_value.split(' '):
                                #print(ocr_data['text'][j+1])
                                if j2==tb_i:
                                    word1 = ocr_data_table['text'][j2]
                                else:
                                    if j2 < len(ocr_data_table['text']):
                                        word1 = word1 + " " + ocr_data_table['text'][j2]
                                word1 = replace_characters(word1)
                                if end_search_value.lower() in word1.lower():
                                    print('Found End Value at ' + end_search_value + ' at : ' + str(ocr_data_table['top'][tb_i]) + 'For : ' + search_term1 + ' - after : ' + str(start_page_top))
                                    if end_search_top==start_page_top:
                                        x2 = ocr_data_table['left'][tb_i]
                                        y2= ocr_data_table['top'][tb_i]
                                    elif end_search_top < ocr_data_table['top'][tb_i]:
                                        x2 = ocr_data_table['left'][tb_i]
                                        y2= ocr_data_table['top'][tb_i]
                                        end_search_top=  ocr_data_table['top'][tb_i]
                                    found_end='Yes'
                                j2=j2+1
                    
            #if x1 != '' and x2 !='' and y1 !='' and y2 !='':
            #print('Found Start : ' + found_start)
            #print('Found end : ' + found_end)
            # if above_val !=0:
            #     if int(ocr_data_table['top'][i]) > above_val:
            #         continue
            trigger_result ="No"
            if below_trigger=='Yes':
                if int(ocr_data_table['top'][i]) > below_val and below_val !=0:
                    #print(below_val)
                    trigger_result='Yes'
            else:
                trigger_result='Yes'

            if above_trigger=='Yes' :
                if int(ocr_data_table['top'][i]) < above_val:
                    trigger_result='Yes'
            else:
                if below_trigger=='No':
                    trigger_result='Yes'                        
            if found_start!= "" and found_end !="" and trigger_result=='Yes':
                #print('Below Trigger : ' + below_trigger + ' ' + str(below_val))
                #print('Above Trigger : ' + above_trigger + ' ' + str(above_val))    
                print(str(y1+height1) + ':' +str(y2) + ',' + str(x1)+':' + str(x2))
                crop_img = orig[y1+height1+round(height1 * search_inc):y2, :]
                #print('./Fields/Table_' +name_without_extension1 + '_Page_'  + str(pages) + '_'  + replace_characters(search_term.split(':')[0])+'.jpg')
                crop_img_path = './Fields/Table_' +name_without_extension1 + '_Page_'  + str(pages) + '_'  + replace_characters(search_term.split(':')[0]) +'.jpg'
                if 1==1:
                #try:

                    cv2.imwrite('./Fields/Table_' +name_without_extension1 + '_Page_'  + str(pages) + '_'  + replace_characters(search_term.split(':')[0]) +'.jpg',crop_img)
                    blob_data = convert_to_binary_data('./Fields/Table_' +name_without_extension1 + '_Page_'  + str(pages) + '_'  + replace_characters(search_term.split(':')[0]) +'.jpg')
                    # table_blob.append({

                    #     'Name':search_term1,
                    #     'blob': blob_data
                    #     })
                    enhance_image(crop_img_path)
                    #try:
                    tb_run_check = ""
                    tb_run_frame=None
                    search_term1= replace_characters(search_term1)
                    tbname1=search_term1.replace(' ','')

                    tbname1 = template_name + "_" + tbname1
                    if len(tbname1) > 120:
                        tbname1 = tbname1[:120]
                    #table_extract(crop_img,tbname1,engine,original_name,noofrows,col_data1)
                    if repeating == 'No':
                        for tb_runs in table_runs:
                            if tb_runs['Name'] == tbname1:
                                tb_run_frame=tb_runs['Frame']
                                tb_run_check = "No"
                    if tb_run_check == "":
                        doc = Image(crop_img_path)
                        
                        extracted_tables = doc.extract_tables(ocr=ocr,
                                                implicit_rows=False, 
                                        implicit_columns=False, 
                                        borderless_tables=False,
                                                min_confidence=50)
                        #doc.to_xlsx("./Output/" + name_without_extension + ".xlsx", extracted_tables)
                        dataframes_tb = []
                        for table in extracted_tables:
                            df1 = table.df
                            dataframes_tb.append(df1)
                            print('Extracting Dataframes') 
                        print('Extracted Dataframes') 
                        print(len(dataframes_tb))
                        if not dataframes_tb:
                            extracted_tables = doc.extract_tables(ocr=ocr,
                                                implicit_rows=True, 
                                        implicit_columns=False, 
                                        borderless_tables=False,
                                                min_confidence=50)
                            for table in extracted_tables:
                                df1 = table.df
                                dataframes_tb.append(df1)
                                print('Extracting with implict rows Dataframes') 
                                
                            
                        if dataframes_tb:
                            combined_df = None
                            combined_df = pd.concat(dataframes_tb, ignore_index=True)
                                #print(combined_df)

                            print(combined_df)
                            df1 = combined_df
                            new_header = df1.iloc[0].replace('\n','') 
                            df1.columns = new_header #set the header row as the df header
                            df1.insert(0,'CIN',CIN) 
                            df1.insert(1,"ScanDate",str(date.today()))
                            for df_row in range(noofrows):
                                df1 = df1.drop(index = df_row)
                                print('deleted')
                            # for col in df1.columns:
                            #     df1[col] = df1[col].astype(str)
                            #     df1[col] = np.where(df1[col].str.contains("\n"), df1[col].str[:-1], df1[col])
                            search_term1= search_term1.replace(' ','').replace('(','').replace(')','')
                            #df1 = df1.loc[:, ~df1.columns.duplicated()]
                            df1.to_csv('./Output/' +  tbname1 + '.csv', index=False)
                            tbname1=search_term1
                            tbname1 = template_name + "_" +  tbname1
                            if len(tbname1) > 120:
                                tbname1 = tbname1[:120]
                            df1.columns = df1.columns.str.replace(r'[^a-zA-Z0-9_]', '', regex=True)
                            df1=truncate_column_names(df1,120)
                            #if df1 != tb_run_frame:
                            
                            #append_dataframe_to_sqlite(df1,original_name,tbname1)
                            print('Calling Dataframe')

                            append_dataframe_to_sql_with_column_check(tbname1,df1)
                                #df1.to_sql(tbname1, con=engine, if_exists='replace', index=False)
                            if repeating=='No':
                                table_runs.append({'Name':tbname1,'Frame':df1})
                # except:
                #     pass
    
def call_ocr(ocr_data_yes,found_instances,Fields_data,clean_data,orig,fnds,name_without_extension,pages,table_data1,engine,original_name,col_data1,repeating_tables1):
    global CIN
    global FIELDS1
    noofrows = 0
    start_page_found = 0
    start_page_top = 0
    #CIN = 'UO1111TNZOZOPTC136012'
    for search_term in Fields_data:
        #print(search_term)
        search_only=""
        template_yes_sent = ""
        search_width = search_term.split(':')[1]
        search_direction = search_term.split(':')[2]
        field_name = search_term.split(':')[0].split('@@')[1]
        try:
            search_only = replace_characters(search_term.split(':')[3])
            #print(search_only)
        except:
            pass
        try:
            template_yes_sent = replace_characters(search_term.split(':')[4])
            #print(template_yes_sent)
        except:
            template_yes_sent=template_yes
            
            pass
        if template_yes_sent == "":
            template_yes_sent=template_yes
        search_term = replace_characters(search_term.split(':')[0].split('@@')[0])
        search_only_result='No'
        radiobutton='No'
        if template_yes==template_yes_sent:
                
            if 'RadioButton' in search_term:
                radiobutton='Yes'
                search_term=search_term.replace("##RadioButton","")
            else:
                radiobutton='No'
            word="" 

            for i in range(len(ocr_data_yes['text'])):
                j=i    
                j1=i     
                
                if search_only != "":
                    tobe_searched = replace_characters(ocr_data_yes['text'][i].lower())
                    if tobe_searched == search_only.split(' ')[0].lower():
                        for tofnd in search_only.split(' '):
                            tobe_searched1 = replace_characters(ocr_data_yes['text'][j1].lower())
                            if j1 ==i:
                                word = tobe_searched1
                            else:
                                if j1 < len(ocr_data_yes['text']):
                                    word =  word + " " + tobe_searched1
                            j1=j1+1

                else:
                    search_only_result='Yes'   
                #print(search_term + ' - ' + search_only + ' - ' + word)
                if word.lower() == search_only.lower() and search_only !="":
                    search_only_result=word
                    #print(search_term + ' - ' + search_only + ' - ' + search_only_result + ' - in page ' + str(pages))
            word="" 
            if search_only_result !='No' and field_name + "##" + search_only not in fields_detected:
                data_extracted = 'No'
                below_val = 0
                above_val = 0
                below_trigger ='No'
                above_trigger='No'
                below_above_text = ''
                if "@@" in search_direction:
                    for val1 in search_direction.split('@@'):
                        if 'below' == val1.split('&&')[0].lower():
                            #print('Searching for below value : ' + val1.split('&&')[1].split('+')[0])
                            below_val= int(returntop(val1.split('&&')[1].split('+')[0],ocr_data_yes))   
                            below_trigger='Yes' 
                            below_above_text=val1.split('&&')[1]
                            #print('Searching for below value : ' + val1.split('&&')[1].split('+')[0] + ' at ' + str(below_val))
                        if 'above' == val1.split('&&')[0].lower():
                            #print('Searching for above value : ' + val1.split('&&')[1].split('+')[0])
                            above_val= int(returntop(val1.split('&&')[1].split('+')[0],ocr_data_yes))
                            above_trigger='Yes'
                            below_above_text=val1.split('&&')[1]
                            
                    #print('Above : ' + str(above_val))
                    #print('Below : ' + str(below_val))
                
                for i in range(len(ocr_data_yes['text'])):
                    #if int(ocr_data_yes['top'][i] > below_valv):#i >= above_val or i <= below_val:
                        #continue
                    # if above_val !=0:
                    #     if int(ocr_data_yes['top'][i]) > above_val:
                    #         continue
                    adds = 0
                    for fld_dt in fields_detected:
                        if fld_dt==field_name + "##" + search_only:
                            adds =1
                    trigger_result ="No"
                    if below_trigger=='Yes':
                        
                            
                        if int(ocr_data_yes['top'][i]) > below_val and below_val !=0:
                            
                            trigger_result='Yes'
                            #print('Below : ' + str(below_val) + ' ' + below_trigger + ' ' + above_trigger + ' ' + trigger_result)
                    else:
                        trigger_result='Yes'

                    if above_trigger=='Yes' :

                        if int(ocr_data_yes['top'][i]) < above_val:
                            trigger_result='Yes'
                    else:
                        if below_trigger=='No':
                            trigger_result='Yes'

                    if data_extracted =='No' and trigger_result=='Yes' and adds==0 :
                        # if field_name=="CIN":
                        #     print('Below Trigger : ' + below_trigger + ' ' + str(below_val))
                        #     print('Above Trigger : ' + above_trigger + ' ' + str(above_val))
                        #     print(below_above_text)
                        j=i    
                        j1=i      
                        to_search = replace_characters(ocr_data_yes['text'][i].lower())
                        if  to_search == replace_characters(search_term.lower()) :
                            width = ocr_data_yes['width'][i]
                            word = ocr_data_yes['text'][i]
                            x = ocr_data_yes['left'][i]
                            y = ocr_data_yes['top'][i]
                            print(word + ' found above ' + str(below_val))
                            
                        elif to_search == replace_characters(search_term.split(' ')[0].lower()) :
                            #print(str(len(search_term.split(' '))))
                            width = ocr_data_yes['width'][i]
                            for tofnd in search_term.split(' '):
                                #print(ocr_data['text'][j+1])
                                if j < len(ocr_data_yes['text']):
                                    to_search1=replace_characters(ocr_data_yes['text'][j].lower())
                                    if j==i:
                                        word = to_search1
                                    else:
                                        
                                        word = word + " " + to_search1
                                        width = width + ocr_data_yes['width'][j]
                                    
                                #print(ocr_data['text'][j])    
                                j=j+1
                        
                        word = replace_characters(word)
                        # if search_term.split(' ')[0]=='Global':
                        #     print('Searching : ' + search_term + ' in ' + word)
                        if replace_characters(search_term.lower()) in word.lower():
                            print(search_term + ' Found : ' + word)
                            x = ocr_data_yes['left'][i]
                            y = ocr_data_yes['top'][i]
                            width1 = ocr_data_yes['width'][i]
                            width2 = ocr_data_yes['width'][i]
                            last_x = ocr_data_yes['left'][i]
                            height = ocr_data_yes['height'][i]
                            # print('Searching : ' + search_term + ' in ' + word)
                            if radiobutton=='Yes':
                                print(search_term)
                            if 'right' in search_direction :
                                lt='0'
                                rt='0'
                                tp='0'
                                bt='0'
                                if '+' in search_direction:
                                    lt = search_direction.split('+')[1]
                                    rt = search_direction.split('+')[2]
                                    tp = search_direction.split('+')[3]
                                    bt = search_direction.split('+')[4]
                                print(str(y-height+round(height*float(tp)))+':'+str(y+(height*3)+ round(height*float(bt)))+','+ str(last_x+width1+round(width1*float(lt)))+':'+str(last_x+width1+round(width*float(search_width))+round(width*float(rt))))
                                crop_img = orig[y-height+round(height*float(tp)):y+(height*3)+ round(height*float(bt)), last_x+width1+round(width1*float(lt)):last_x+width1+round(width*float(search_width))+round(width*float(rt))]
                                #crop_img = orig[y-height:y+(height*2), last_x+width1:page_width]
                                #cv2.imshow("cropped", crop_img)
                                field_name=replace_characters(field_name)
                                field_file = './Fields/' +name_without_extension +  '_'  + field_name.replace('/','').replace("'","") +'.jpg'
                                field_file = './Fields/' + field_name.replace('/','').replace("'","") + '_' + name_without_extension +'.jpg'
                                cv2.imwrite(field_file,crop_img)
                                blob_data = convert_to_binary_data(field_file)
                                #cv2.waitKey(0)
                                scale_factor = 2
                                upscaled = cv2.resize(crop_img, None, fx=scale_factor, fy=scale_factor, interpolation=cv2.INTER_LINEAR)
                                blur = cv2.blur(upscaled, (5, 5))
                                crop_img=blur
                                field_value=""
                                if radiobutton=='Yes':
                                    field_value = pytesseract.image_to_string(identify_selected_radio_button(field_file,search_term),config='--psm 6')
                                    print('Radio Button for ' + search_term)
                                    print(field_value)
                                else:
                                    #field_value = pytesseract.image_to_string(crop_img,config='--psm 6')

                                    #if field_value.strip()=="":
                                    if field_name=="CIN":
                                        result = fieldocr.ocr(field_file)
                                        for line in result:
                                            for word_info in line:
                                                text = word_info[1][0] # Access the recognized text
                                                if field_value == "":
                                                    field_value = text
                                                else :

                                                    field_value = field_value + ' ' + text
                                        print(field_value)
                                    else:
                                        result = reader.readtext(crop_img,low_text=0.3)
                                        for (bbox, text, prob) in result:
                                            print(f"Detected Text: '{text}' (Confidence: {prob:.2f})")
                                            if field_value == "":
                                                field_value = text
                                            else :

                                                field_value = field_value + ' ' + text
                                        #print(field_value)
                                    #print(reader.readtext(crop_img))
                                
                                for cln in clean_data:
                                    #print(cln)
                                    field_value=field_value.replace(cln,'')
                                field_value= field_value.replace('\n',' ').strip()
                                
                                
                                if adds == 0:
                                    # found_instances.append({
                                    #     'text': field_name,
                                    #     #'bbox': (x, y, x + width, y + height),
                                    #     'value': field_value
                                    # })
                                    found_instances.append({
                                        field_name : field_value
                                    })
                                    if field_name=="CIN":
                                        CIN = field_value
                                    if FIELDS1=="{":

                                        FIELDS1=FIELDS1 + "'" + field_name + "'" + ":['" + field_value.replace("'","") + "']"
                                    else:
                                        FIELDS1=FIELDS1 + ",'" + field_name + "'" + ":['" + field_value.replace("'","") + "']"
                                    MGT_word =""
                                    # if 'CIN' in word :
                                    #     MGT_word='CIN'
                                    # else:
                                    #     MGT_word=word[:50]
                                    # if MGT_word not in AOC4_DATAFRAME.columns:
                                    #     AOC4_DATAFRAME.insert(0,MGT_word ,[field_value])
                                    # else:
                                    #     AOC4_DATAFRAME.at[0,word]=field_value
                                    
                                    # #print('PAN is :' + PAN)
                                    
                                    fields_detected.append(field_name + "##" + search_only)
                                    data_extracted='Yes'
                            elif 'bottom' in search_direction :
                                lt='0'
                                rt='0'
                                tp='0'
                                bt='0'
                                
                                if '+' in search_direction:
                                    lt = search_direction.split('+')[1]
                                    rt = search_direction.split('+')[2]
                                    tp = search_direction.split('+')[3]
                                    bt = search_direction.split('+')[4]
                                print(str(y+height+round(height*float(tp))) + ':' + str(round(y+height+(height*float(search_width))+height*float(bt))) + ',' + str( round(x+(width2*float(lt)))) + ':' + str(x+(width*2)+round((width * float(rt)))))
                                crop_img = orig[y+height+round(height*float(tp)):round(y+height+(height*float(search_width))+height*float(bt)), round(x+round((width2*float(lt)))):round(x+(width*2)+round((width * float(rt))))]
                                #crop_img = orig[y-height:y+(height*2), last_x+width1:page_width]
                                #cv2.imshow("cropped", crop_img)
                                field_file = './Fields/' +name_without_extension +  '_'  + search_term.replace('/','').replace("'","") +'.jpg'
                                
                                field_file = './Fields/' + field_name.replace('/','').replace("'","") + '_' + name_without_extension +'.jpg'
                                cv2.imwrite(field_file,crop_img)
                                scale_factor = 2
                                upscaled = cv2.resize(crop_img, None, fx=scale_factor, fy=scale_factor, interpolation=cv2.INTER_LINEAR)
                                blur = cv2.blur(upscaled, (5, 5))
                                crop_img=blur
                                blob_data = convert_to_binary_data(field_file)
                                #cv2.waitKey(0)
                                field_value=""
                                if radiobutton=='Yes':
                                    field_value = pytesseract.image_to_string(identify_selected_radio_button(field_file,search_term),config='--psm 6')
                                else:
                                    #field_value = pytesseract.image_to_string(crop_img,config='--psm 6')
                                    result = reader.readtext(crop_img)
                                    for (bbox, text, prob) in result:
                                        print(f"Detected Text: '{text}' (Confidence: {prob:.2f})")
                                        if field_value == "":
                                            field_value = text
                                        else :
                                            field_value = field_value + ' ' + text
                                for cln in clean_data:
                                    field_value=field_value.replace(cln,'')
                                field_value= field_value.replace('\n',' ').strip()
                                adds = 0
                                for fld_dt in fields_detected:
                                    if fld_dt==field_name + "##" + search_only:
                                        adds =1
                                if adds == 0:
                                    # found_instances.append({
                                    #     'text': field_name,
                                    #     #'bbox': (x, y, x + width, y + height),
                                    #     'value': field_value
                                    # })
                                    found_instances.append({
                                        field_name : field_value
                                    })
                                    if FIELDS1=="{":

                                        FIELDS1=FIELDS1 + "'" + field_name + "'" + ":['" + field_value.replace("'","") + "']"
                                    else:
                                        FIELDS1=FIELDS1 + ",'" + field_name + "'" + ":['" + field_value.replace("'","") + "']"
                                    
                                    fields_detected.append(field_name + "##" + search_only)
                                    data_extracted='Yes'
        
    if CIN!="":
    #if 1==1:
        Extrat_Tables(table_data1,ocr_data_yes,pages,'No',name_without_extension)
        #print('Sending Repeating data :' + repeating_tables)
        #Extrat_Tables(repeating_tables1,ocr_data_yes,pages,'Yes')
 
    return found_instances
 
        
config.read('settings.ini')
print('Reading Config')
input_direc = r"./Input"
total_input_files = len(os.listdir(input_direc))
direc_1= r"./Processed1"
if os.path.exists(direc_1):
    shutil.rmtree(direc_1)
os.makedirs(direc_1)

direc_2 = r"./Processed"
if os.path.exists(direc_2):
    shutil.rmtree(direc_2)
os.makedirs(direc_2)
direc_3= r"./Output"
if os.path.exists(direc_3):
    shutil.rmtree(direc_3) 
jpe = ""
jpe= "Yes"
os.makedirs(direc_3) 

file_name= []
#pdf = [convert_from_path(in_file, 500) for in_file in glob.glob(r"./Input/*.pdf")]
#total_no_pdf = len(pdf)     
# Accessing values
template='Test'
template = "MGT7-Data"
#template = "AOC4-Data"
#template = "PAS3-Data"
template_name=""

if 'mgt7' in template.lower():
    template_name="MGT"
elif 'aoc' in template.lower():
    template_name="AOC"
elif 'pas' in template.lower():
    template_name="PAS"
else:
    template_name="Test"
print(template_name)
Fields_data=config.get(template,"Fields").split(',')
clean_data=config.get(template,"Cleandata").split(',')
table_data=config.get(template,"Tables").split(',')
print_fields=config.get(template,"PrintFields").split(',')
page_merge=config.get(template,"Pagemerge")
page_trim=config.get(template,"Pagetrim")
template_type=config.get(template,"template_type").split(',')

repeating_tables=config.get(template,"RepeatingTables").split(',')
print(repeating_tables)


Col_Data=config.get(template,"Colnames").split(',')
connectionstring = config.get(template,"SQLConnection")
found_instances = []
#print(table_data)
pytesseract.pytesseract.tesseract_cmd = r'C:/Users/cchalap/AppData/Local/Programs/Tesseract-OCR/tesseract.exe'
pdf_folder='Input'
output_folder = 'Processed1'
print('Searching for files')
for filename in os.listdir('./Input'):
    pdf_path = os.path.join(pdf_folder, filename)
    pdf_name = os.path.splitext(filename)[0]  # Get PDF name without extension
    name_without_extension=pdf_name
    original_name=pdf_name
    xmlname = name_without_extension +'.xml'
    xmlpath = os.path.join(output_folder,xmlname)
    print(f"Processing '{filename}'...")
    pg = 0
    page_set = fitz.open(pdf_path)
    for page in page_set:
        image_filename = f"{pdf_name}_page_{pg+1}.png"
        image_path = os.path.join(output_folder, image_filename)
        uploaded_file=image_path
        pix = page.get_pixmap(matrix=magnify) # Render page to an image
        pix.save(image_path) 
        print(f"  Saved: {image_filename}")
        pg=pg+1
    
    CIN=""
    table_runs=[]
    fields_detected=[]
    repeating_table_runs=[]
    FIELDS1="{"
    template_yes=''
    pg=0
    for pg, page in enumerate(page_set):
        page_no = pg
        if page_no>=0: #==15 or page_no==17:
            image_filename = f"{pdf_name}_page_{pg+1}.png"
            next_image_filename = f"{pdf_name}_page_{pg+2}.png"
            next_image_filename1 = f"{pdf_name}_page_{pg+3}.png"
            image_path = os.path.join(output_folder, image_filename)
            next_image_path = os.path.join(output_folder, next_image_filename)
            next_image_path1 = os.path.join(output_folder, next_image_filename1)
            if os.path.isfile(next_image_path):
                merge_image_filename = f"{pdf_name}_page_{pg+1}_merged.png"
                merge_image_path = os.path.join(output_folder, merge_image_filename)
                
                uploaded_file=merge_image_path
                image1 = cv2.imread(image_path)
                image2 = cv2.imread(next_image_path)
                try:
                    image3 = cv2.imread(next_image_path1)
                except:
                    pass
                image_filename=merge_image_filename
                #bbox = image1.getbbox()
                if len(image1.shape) == 2:  # Grayscale image
                    rows, cols = image1.shape
                    channels = 1  # Or handle as needed
                elif len(image1.shape) == 3:  # Color image
                    rows, cols, channels = image1.shape
                if len(image2.shape) == 2:  # Grayscale image
                    rows1, cols1 = image2.shape
                    channels1 = 1  # Or handle as needed
                elif len(image2.shape) == 3:  # Color image
                    rows1, cols1, channels1 = image2.shape
                #print (rows)
                #print(int(rows - (int(rows)*5/100)))
                y2 = int(rows - (int(rows)*int(page_trim)/100))
                x1=0
                y1=0
                x2 = cols

                yy2 = rows1
                xx1=0
                yy1=int(int(rows1)*(int(page_trim)/2)/100)
                xx2 = cols1
                try:
                    if len(image3.shape) == 2:  # Grayscale image
                        rows2, cols2 = image3.shape
                        channels1 = 1  # Or handle as needed
                    elif len(image3.shape) == 3:  # Color image
                        rows2, cols2, channels2 = image3.shape
                    yyy2 = rows2
                    xxx1=0
                    yyy1=int(int(rows2)*(int(page_trim)/2)/100)
                    xxx2 = cols2
                    crop_img2 = image3[yyy1:yyy2,xxx1:xxx2]
                    cv2.imwrite('Cropped2.jpg',crop_img2)
                except:
                    pass    
                crop_img = image1[y1:y2,x1:x2]
                crop_img1 = image2[yy1:yy2,xx1:xx2]
                cv2.imwrite('Cropped.jpg',crop_img)
                cv2.imwrite('Cropped1.jpg',crop_img1)
                image1 = PIL.Image.open('Cropped.jpg')
                image2 = PIL.Image.open('Cropped1.jpg')
                widths, heights = zip(*(i1.size for i1 in [image1, image2])) # Add all images to the list
                max_width = max(widths)
                total_height = sum(heights)
                merged_image = PIL.Image.new('RGB', (max_width, total_height)) # Or 'RGBA' if you need transparency
                y_offset = 0
                for imgs in [image1, image2]: # Iterate through all your images
                    merged_image.paste(imgs, (0, y_offset))
                    y_offset += imgs.height
                merged_image.save(merge_image_path)
                if str(page_merge) == '3' and os.path.isfile(next_image_path1):
                    image1 = PIL.Image.open(merge_image_path)
                    image2 = PIL.Image.open('Cropped2.jpg')
                    widths, heights = zip(*(i1.size for i1 in [image1, image2])) # Add all images to the list
                    max_width = max(widths)
                    total_height = sum(heights)
                    merged_image = PIL.Image.new('RGB', (max_width, total_height)) # Or 'RGBA' if you need transparency
                    y_offset = 0
                    for imgs in [image1, image2]: # Iterate through all your images
                        merged_image.paste(imgs, (0, y_offset))
                        y_offset += imgs.height
                    print('Merging 3rd Page')
                    merged_image.save(merge_image_path)
            else:
                uploaded_file=image_path
            image = cv2.imread(uploaded_file)
            image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            orig = image
            
            print(uploaded_file)
            #print(connectionstring)
            ocr_data = pytesseract.image_to_data(orig, lang="eng",config='--psm 11',output_type=pytesseract.Output.DICT)
            ocr_data1 = pytesseract.image_to_data(orig, lang="eng",config='--psm 6',output_type=pytesseract.Output.DICT)
            
            if page_no==0:
                ocr_template_data = ocr_data
                for search_template in template_type:
                    word=""
                    #print(search_template)
                    search_template_text =search_template.split(':')[0]
                    search_template_value = replace_characters(search_template.split(':')[1])
                    #print(search_template_value)
                    if search_template_value != "":
                        for o in range(len(ocr_data['text'])):
                            j=o   
                            j1=o   
                            tobe_searched = replace_characters(ocr_data['text'][o].lower())
                            if tobe_searched == search_template_value.split(' ')[0].lower():
                                #print(tobe_searched)
                                for tofnd in search_template_value.split(' '):
                                    tobe_searched1 = replace_characters(ocr_data['text'][j1].lower())
                                    #print(tobe_searched1)
                                    if j1 ==o:
                                        word = tobe_searched1
                                    else:
                                        if j1 < len(ocr_data['text']):
                                            word =  word + " " + tobe_searched1
                                    j1=j1+1
                                    #print(word)

                         
                        #print(search_term + ' - ' + search_only + ' - ' + word)
                        if word.lower() == search_template_value.lower():
                            
                            template_yes=search_template_text
                            print('Template Identified as : ' + template_yes)
                            #print(search_term + ' - ' + search_only + ' - ' + search_only_result + ' - in page ' + str(pages))
                    word="" 
            if template_yes=="":
                ocr_template_data = ocr_data1
                for search_template in template_type:
                    word=""
                    #print(search_template)
                    search_template_text =search_template.split(':')[0]
                    search_template_value = replace_characters(search_template.split(':')[1])
                    #print(search_template_value)
                    if search_template_value != "":
                        for o in range(len(ocr_data1['text'])):
                            j=o   
                            j1=o   
                            tobe_searched = replace_characters(ocr_data1['text'][o].lower())
                            if tobe_searched == search_template_value.split(' ')[0].lower():
                                #print(tobe_searched)
                                for tofnd in search_template_value.split(' '):
                                    tobe_searched1 = replace_characters(ocr_data1['text'][j1].lower())
                                    #print(tobe_searched1)
                                    if j1 ==o:
                                        word = tobe_searched1
                                    else:
                                        if j1 < len(ocr_data1['text']):
                                            word =  word + " " + tobe_searched1
                                    j1=j1+1
                                    #print(word)

                         
                        #print(search_term + ' - ' + search_only + ' - ' + word)
                        if word.lower() == search_template_value.lower():
                            
                            template_yes=search_template_text
                            print('Template Identified as : ' + template_yes)
                            #print(search_term + ' - ' + search_only + ' - ' + search_only_result + ' - in page ' + str(pages))
                    word="" 

            df = pd.DataFrame.from_dict(ocr_data, orient='columns')
            
            
            try:
                df.to_csv('./Extracted OCR/' + image_filename + '_' + 'PSM11.csv', index=False)
            except:
                pass
            df = pd.DataFrame.from_dict(ocr_data1, orient='columns')
            
            try:
                df.to_csv('./Extracted OCR/' + image_filename + '_' + 'PSM6.csv', index=False)
            except:
                pass
            fnds=[]
            if 1==1:
            #try:
                found_instances= call_ocr(ocr_data,found_instances,Fields_data,clean_data,orig,fnds,name_without_extension,page_no,table_data,engine,original_name,Col_Data,repeating_tables)
            #except:
            #    pass
            #try:
                found_instances= call_ocr(ocr_data1,found_instances,Fields_data,clean_data,orig,fnds,name_without_extension,page_no,table_data,engine,original_name,Col_Data,repeating_tables)
            #except:
            #    pass
    
    for inst in found_instances:
        print(inst)
    df=pd.DataFrame(found_instances)
    SHARECAPITAL = ""
    df.to_csv('./Extracted OCR/' +  original_name + '.csv', index=False)
    gl_fields = [CIN,PAN,COMPANY,EMAILS,PHONE]
    df.replace('Identity Number (CIN)', 'CIN')
    try:

        if CATEGORYOF.lower() in COMPANYSHARE.lower():
            TYPEOF = COMPANYSHARE.split(CATEGORYOF)[0]
            SUBCATEGORYOF= COMPANYSHARE.split(CATEGORYOF)[1].split('company is having')[0]
    except Exception:
        pass
    #if "MGT7" in template:
    FIELDS1 = FIELDS1.replace('}','')
    FIELDS1=FIELDS1 + "}"
    
    #print(DF_LISTS)
    df_fields = pd.DataFrame()
    df_fields = pd.DataFrame.from_dict(ast.literal_eval(FIELDS1))

    ##append_dataframe_to_sql_with_column_check(template_name + '_Fields',df_fields)
    
