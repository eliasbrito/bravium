DROP TABLE public.final_dimpdv;
DROP TABLE public.final_dpdv_unificada;

CREATE TABLE public.final_dimpdv AS
SELECT * FROM ambev_curated_datalake.dimpdv WHERE 1=0;

CREATE TABLE public.final_dpdv_unificada AS
SELECT * FROM ambev_curated_datalake.dpdv_unificada WHERE 1=0;

COPY public.staging_dimpdv
FROM 's3://bravium-dl-curated-us-east-1-532931296774-dev/ambev_curated_dev/dimpdv/'
IAM_ROLE 'arn:aws:iam::532931296774:role/bravium-dl-redshift-cluster-role-dev'
FORMAT AS PARQUET;

COPY public.staging_dpdv_unificada
FROM 's3://bravium-dl-curated-us-east-1-532931296774-dev/ambev_curated_dev/dpdv_unificada/'
IAM_ROLE 'arn:aws:iam::532931296774:role/bravium-dl-redshift-cluster-role-dev'
FORMAT AS PARQUET;




DROP TABLE public.final_fato_pdv_mes;

CREATE TABLE public.final_fato_pdv_mes AS
SELECT * FROM ambev_curated_datalake.fato_pdv_mes WHERE 1=0;

ALTER TABLE public.final_fato_pdv_mes DROP COLUMN insert_date_year;
ALTER TABLE public.final_fato_pdv_mes DROP COLUMN insert_date_month;
ALTER TABLE public.final_fato_pdv_mes DROP COLUMN insert_date_day;

SELECT COUNT(*) FROM public.final_fato_pdv_mes
WHERE insert_date::timestamp >= '2025-03-01 00:00:00'
  AND insert_date::timestamp <= '2025-05-01 23:59:59';

DELETE FROM public.final_fato_pdv_mes
WHERE insert_date::timestamp >= '2025-03-01 00:00:00'
  AND insert_date::timestamp <= '2025-05-01 23:59:59';

COPY public.final_fato_pdv_mes
FROM 's3://bravium-dl-curated-us-east-1-532931296774-dev/ambev_curated_dev/fato_pdv_mes/'
IAM_ROLE 'arn:aws:iam::532931296774:role/bravium-dl-redshift-cluster-role-dev'
FORMAT AS PARQUET;




DROP TABLE public.new_final_fato_pdv_mes;

CREATE TABLE public.new_final_fato_pdv_mes AS
SELECT * FROM ambev_curated_datalake.fato_pdv_mes WHERE 1=0;

SELECT COUNT(*) FROM public.new_final_fato_pdv_mes
WHERE insert_date::timestamp >= '2025-03-01 00:00:00'
  AND insert_date::timestamp <= '2025-05-01 23:59:59';

DELETE FROM public.new_final_fato_pdv_mes
WHERE insert_date::timestamp >= '2025-03-01 00:00:00'
  AND insert_date::timestamp <= '2025-05-01 23:59:59';

INSERT INTO public.new_final_fato_pdv_mes
SELECT *
FROM ambev_curated_datalake.fato_pdv_mes
WHERE insert_date::timestamp >= '2025-03-01 00:00:00'
  AND insert_date::timestamp <= '2025-05-01 23:59:59';

COPY public.new_final_fato_pdv_mes
FROM 's3://bravium-dl-curated-us-east-1-532931296774-dev/ambev_curated_dev/fato_pdv_mes/'
IAM_ROLE 'arn:aws:iam::532931296774:role/bravium-dl-redshift-cluster-role-dev'
FORMAT AS PARQUET;



