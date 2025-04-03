def get_schema_for_iceberg(df):
    """Função dedicada a criar o esquema para tabela iceberg a partir do esquema do dataframe spark

    Args:
        df (pyspark.sql.dataframe.DataFrame): Dataframe do qual deve ser extraído o esquema

    Returns:
        string: string com o esquema do dataframe no formato necessário para tabela iceberg
    """
    iceberg_schema = ", ".join([f"{field.name} {field.dataType.simpleString().upper()}" for field in df.schema])

    return iceberg_schema

def create_iceberg_table_if_not_exists(spark, database, table, source_name, owner_name, context_name, iceber_schema, destination_bucket_path, partitioned_by):
    """Função para criar tabela iceberg caso não exista no glue data catalog

    Args:
        table (string): Nome da tabela
        iceber_schema (string): String com o esquema da tabela no formato exigido pelo iceberg
        destination_bucket_path (string): Caminho de destino para o bucket correto
        partitioned_by (string): Nome da coluna de particionamento ou lista no formato (PART1, PART2, bucket(n, PART3))
    """
    print(f"Criando Tabela {table}")

    _partition_text = ""
    if partitioned_by:
        _partition_text = f"""PARTITIONED BY ({partitioned_by})"""

    spark.sql(f"""
            CREATE TABLE IF NOT EXISTS glue_catalog.{database}.{table} (
            {iceber_schema}
            ) USING iceberg
            {_partition_text}
            LOCATION '{destination_bucket_path}/{source_name}/{owner_name}/{context_name}/{table}/'
        """)

def column_evolution(spark, source_df, database, table):
    """Função para verificar se existem novas colunas na tabela e adicionam à tabela do iceberg

    Args:
        source_df (pyspark.sql.dataframe.DataFrame): Dataframe que está chegando da origem
        table (string): tabela que está sendo tratada
    """

    dest_df = spark.sql(f"SELECT * FROM glue_catalog.{database}.{table} limit 1")

    source_schema = get_schema_for_iceberg(source_df)
    dest_schema = get_schema_for_iceberg(dest_df)

    source = source_schema.split(", ")
    dest = dest_schema.split(", ")

    source_list = [item.split(" ")[0] for item in source]
    dest_list = [item.split(" ")[0] for item in dest]

    diff = list(set(source_list) - set(dest_list))

    if diff:
        new_columns = []

        for column in diff:
            for item in source:
                if column == item.split(" ")[0]:
                    new_columns.append(f"{column} {item.split(' ')[1]}")


        columns_add = ", ".join(new_columns)

        query = f'ALTER TABLE glue_catalog.{database}.{table} ADD COLUMNS ({columns_add})'

        spark.sql(query)