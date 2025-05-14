-- ==========================
-- CRIAÇÃO DOS USUÁRIOS
-- ==========================
CREATE USER dashboard_user PASSWORD 'x7W9pLf2QrKj0abM';
CREATE USER analytics_user PASSWORD 'f3Nvm28qR7TzLxgB';
CREATE USER load_data_user PASSWORD 't5GbRq02KcnL89uW';

-- ==========================
-- CRIAÇÃO DOS GRUPOS
-- ==========================
CREATE GROUP bi_group;
CREATE GROUP analytics_group;
CREATE GROUP load_data_group;

-- ==========================
-- ATRIBUIÇÃO DOS USUÁRIOS AOS GRUPOS
-- ==========================
ALTER GROUP bi_group ADD USER dashboard_user;
ALTER GROUP analytics_group ADD USER analytics_user;
ALTER GROUP load_data_group ADD USER load_data_user;

-- ==========================
-- PERMISSÕES: DASHBOARD_USER
-- Apenas leitura no schema public
-- ==========================
GRANT USAGE ON SCHEMA public TO GROUP bi_group;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO GROUP bi_group;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT ON TABLES TO GROUP bi_group;

-- ==========================
-- PERMISSÕES: LOAD_DATA_USER
-- Acesso total em todo o banco, inclusive criar schemas
-- ==========================
GRANT CREATE ON DATABASE bravium_dl_database_dev TO GROUP load_data_group;

GRANT USAGE, CREATE ON SCHEMA public TO GROUP load_data_group;
GRANT USAGE, CREATE ON SCHEMA external_ambev TO GROUP load_data_group;
GRANT USAGE, CREATE ON SCHEMA external_terraform TO GROUP load_data_group;

GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO GROUP load_data_group;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA external_ambev TO GROUP load_data_group;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA external_terraform TO GROUP load_data_group;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT ALL PRIVILEGES ON TABLES TO GROUP load_data_group;
ALTER DEFAULT PRIVILEGES IN SCHEMA external_ambev
  GRANT ALL PRIVILEGES ON TABLES TO GROUP load_data_group;
ALTER DEFAULT PRIVILEGES IN SCHEMA external_terraform
  GRANT ALL PRIVILEGES ON TABLES TO GROUP load_data_group;

-- ==========================
-- PERMISSÕES: ANALYTICS_USER
-- Leitura em todos os schemas + criação total no public
-- ==========================
-- Acesso de leitura
GRANT USAGE ON SCHEMA public TO GROUP analytics_group;
GRANT USAGE ON SCHEMA external_ambev TO GROUP analytics_group;
GRANT USAGE ON SCHEMA external_terraform TO GROUP analytics_group;

GRANT SELECT ON ALL TABLES IN SCHEMA public TO GROUP analytics_group;
GRANT SELECT ON ALL TABLES IN SCHEMA external_ambev TO GROUP analytics_group;
GRANT SELECT ON ALL TABLES IN SCHEMA external_terraform TO GROUP analytics_group;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT ON TABLES TO GROUP analytics_group;
ALTER DEFAULT PRIVILEGES IN SCHEMA external_ambev
  GRANT SELECT ON TABLES TO GROUP analytics_group;
ALTER DEFAULT PRIVILEGES IN SCHEMA external_terraform
  GRANT SELECT ON TABLES TO GROUP analytics_group;

-- Permissão para criar qualquer coisa no schema public
GRANT CREATE ON SCHEMA public TO GROUP analytics_group;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT ALL PRIVILEGES ON TABLES TO GROUP analytics_group;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT ALL PRIVILEGES ON FUNCTIONS TO GROUP analytics_group;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT ALL PRIVILEGES ON PROCEDURES TO GROUP analytics_group;
