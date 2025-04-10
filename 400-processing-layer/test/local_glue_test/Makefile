SILVER_JSON_INPUT2 = "{\"extract_date\": \"2013-04-10\", \"lambda_items\": [{\"name\": \"vehicle_pieces\", \"id_column_name\": \"updated_at\", \"partition_column_name\": \"vehicle_part_brand_id\"}, {\"name\": \"vehicle_brands\", \"id_column_name\": \"updated_at\"}, {\"name\": \"vehicle_types\", \"id_column_name\": \"updated_at\"}, {\"name\": \"vehicle_brand_vehicle_types\", \"id_column_name\": \"updated_at\"}, {\"name\": \"vehicles\", \"id_column_name\": \"updated_at\"}, {\"name\": \"vehicle_models\", \"id_column_name\": \"updated_at\"}, {\"name\": \"vehicle_engines\", \"id_column_name\": \"updated_at\"}, {\"name\": \"vehicle_model_years\", \"id_column_name\": \"updated_at\"}, {\"name\": \"vehicle_compositions\", \"id_column_name\": \"updated_at\"}, {\"name\": \"vehicle_part_compositions\", \"id_column_name\": \"updated_at\"}, {\"name\": \"vehicle_parts\", \"id_column_name\": \"updated_at\"}, {\"name\": \"vehicle_part_categories\", \"id_column_name\": \"updated_at\"}, {\"name\": \"vehicle_part_category_types\", \"id_column_name\": \"updated_at\"}, {\"name\": \"vehicle_part_regions\", \"id_column_name\": \"updated_at\"}, {\"name\": \"vehicle_part_composition_pieces\", \"id_column_name\": \"updated_at\"}, {\"name\": \"fipe_codes\", \"id_column_name\": \"updated_at\"}]}"

SILVER_JSON_INPUT3 = "{\"extract_date\": \"2013-04-10\", \"lambda_items\": [{\"name\": \"vehicle_part_composition_pieces\", \"id_column_name\": \"updated_at\"}, {\"name\": \"fipe_codes\", \"id_column_name\": \"updated_at\"}]}"

SILVER_JSON_INPUT = "{\"extract_date\": \"2023-02-01\", \"full_load\": \"False\", \"lambda_items\": [{\"name\": \"vehicle_brands\", \"update_column_name\": \"\"}], \"ecs_items\": [{\"name\": \"vehicle_pieces\", \"id_column_name\": \"updated_at\", \"partition_column_name\": \"\", \"update_column_name\": \"updated_at\"}]}"

GOLD_JSON_INPUT = "{\"table_name\": \"vehicle_assembly\", \"partition_column_name\": \"vehicle_brand\", \"upsert_columns\": [\"vehi_comp_id\", \"part_id\", \"piece_id\"]}"

run_silver:
	python3 local_glue_bronze_silver.py "--input" $(SILVER_JSON_INPUT) "--source_bucket_name" "cilia-1bronze-us-east-2-381492004310-sandbox" "--destination_bucket_name" "cilia-2silver-us-east-2-381492004310-sandbox" --"source_name" "CILIA" "--owner_name" "WEB" "--context_name" "DB" "--silver_database_name" "silver_cilia_web_db_sandbox" 

run_gold:
	python3 local_glue_silver_gold.py "--input" $(GOLD_JSON_INPUT) "--source_bucket_name" "cilia-2silver-us-east-2-381492004310-sandbox" "--destination_bucket_name" "cilia-3gold-us-east-2-381492004310-sandbox" --"source_name" "CILIA" "--owner_name" "WEB" "--context_name" "DB" "--gold_database_name" "gold_cilia_web_db_sandbox" "--silver_database_name" "silver_cilia_web_db_sandbox" 

run_gold_new:
	python3 new_silver_gold.py "--input" $(GOLD_JSON_INPUT) "--source_bucket_name" "cilia-2silver-us-east-2-381492004310-sandbox" "--destination_bucket_name" "cilia-3gold-us-east-2-381492004310-sandbox" --"source_name" "CILIA" "--owner_name" "WEB" "--context_name" "DB" "--gold_database_name" "gold_cilia_web_db_sandbox" "--silver_database_name" "silver_cilia_web_db_sandbox" 

run_silver_new:
	python3 test_silver.py "--input" $(SILVER_JSON_INPUT) "--source_bucket_name" "cilia-1bronze-us-east-2-381492004310-sandbox" "--destination_bucket_name" "cilia-2silver-us-east-2-381492004310-sandbox" --"source_name" "CILIA" "--owner_name" "WEB" "--context_name" "DB" "--silver_database_name" "silver_cilia_web_db_sandbox" 

test_gold:
	python3 local_glue_new_partition.py "--input" $(GOLD_JSON_INPUT) "--source_bucket_name" "cilia-2silver-us-east-2-381492004310-sandbox" "--destination_bucket_name" "cilia-3gold-us-east-2-381492004310-sandbox" --"source_name" "CILIA" "--owner_name" "WEB" "--context_name" "DB" "--gold_database_name" "gold_cilia_web_db_sandbox" "--silver_database_name" "silver_cilia_web_db_sandbox" 

run_local_glue:
	docker run -it \
		-v $$(pwd):/home/glue_user/workspace/ \
		-v $$HOME/.aws:/home/glue_user/.aws \
		-e AWS_PROFILE=default \
		-e DISABLE_SSL=true \
		-e DATALAKE_FORMATS=iceberg \
		--rm \
		-p 4040:4040 \
		-p 18080:18080 \
		--name glue_pyspark \
		amazon/aws-glue-libs:glue_libs_4.0.0_image_01 pyspark

run_local_glue_new:
	docker run -it \
		-v $$(pwd):/home/glue_user/workspace/ \
		-v $$HOME/.aws:/home/glue_user/.aws \
		-e AWS_PROFILE=default \
		-e DISABLE_SSL=true \
		-e DATALAKE_FORMATS=iceberg \
		--rm \
		-p 4040:4040 \
		-p 18080:18080 \
		--name glue_pyspark \
		amazon/aws-glue-libs:5.0.2 pyspark