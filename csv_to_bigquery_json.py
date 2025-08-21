
import csv
import json
import sys

def convert_csv_to_bigquery_json(csv_file_path, json_file_path):
    columns = []
    with open(csv_file_path, 'r', encoding='utf-8-sig') as csvfile:
        reader = csv.reader(csvfile)
        header = next(reader)
        for row in reader:
            if not row:
                continue
            
            technical_name = row[1]
            business_definition = row[3]
            data_type = row[4].split('(')[0].upper()

            # Remap data types to BigQuery data types
            if data_type == 'NUMERIC':
                bq_data_type = 'NUMERIC'
            elif data_type == 'INT64':
                bq_data_type = 'INTEGER'
            elif data_type == 'STRING':
                bq_data_type = 'STRING'
            elif data_type == 'DATE':
                bq_data_type = 'DATE'
            elif data_type == 'DATETIME':
                bq_data_type = 'DATETIME'
            else:
                bq_data_type = 'STRING' # Default to string if unknown

            columns.append({
                "name": technical_name,
                "type": bq_data_type,
                "mode": "NULLABLE",
                "description": business_definition
            })

    table_name = csv_file_path.split('/')[-1].replace('.csv', '')
    table_data = {
        "table_id": table_name,
        "description": table_name,
        "columns": columns
    }

    with open(json_file_path, 'w') as jsonfile:
        json.dump(table_data, jsonfile, indent=2)

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Usage: python csv_to_bigquery_json.py <input_csv_file> <output_json_file>")
        sys.exit(1)
    
    input_csv = sys.argv[1]
    output_json = sys.argv[2]
    convert_csv_to_bigquery_json(input_csv, output_json)
    print(f"Successfully converted {input_csv} to {output_json}")
