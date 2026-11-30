import pandas as pd
import glob

# Obtener la lista de todos los archivos CSV en la carpeta actual
# Se excluye 'data.csv' para evitar que se duplique la información si ejecutas el script más de una vez
archivos_csv = [archivo for archivo in glob.glob("*.csv") if archivo != "data.csv"]

# Leer cada archivo y almacenarlo en una lista de DataFrames
dataframes = [pd.read_csv(archivo) for archivo in archivos_csv]

# Concatenar todos los DataFrames respetando las columnas
df_final = pd.concat(dataframes, ignore_index=True)

# Exportar el resultado a un nuevo archivo llamado data.csv
df_final.to_csv("data.csv", index=False)