# 400-Processing Layer #

Layer responsável pela camada de computação onde é realizado o processamento dos dados dos buckets de:

* Ingestão na Raw
* Raw para Cleaned 
* Cleaned para Curated

### Recursos criados ###

Para realizar o processamento desses dados são criados um lambda para o processo de extração incremental, 2 glue jobs e um ECS Fargate para o processo de carga histórica.

* _401-lambda_

    Nessa camada é criado o lambda que lê os parâmetros de controle do processo de extração incremental no dynamo. O serviço é criado no arquivo ```main.tf``` onde realizamos a chamada do modulo.
    Além do Lambda temos os resources para criação das roles/policies utilizadas pelo lambda que se encontram no arquivo ```iam.tf```.

* _402-extractions_

    Nessa camada são criados os processos responsáveis pela extração dos dados nas fontes de origem e a escrita desses dados no bucket de raw. Dois processos foram adotados, sendo lambda para o processamento que ocorre a cada 30 miuntos e glue para os processamentos com intervalo igual ou superior a 24 horas. A estrutura de pastas está definida da seguinte forma:
    * _001-bravium_

        Nessa camada são criados os processos responsáveis pela extrações da Bravium que ocorrem a cada 30 miuntos e são executados pelo lambda.
    * _002-ambev_

        Embora o nome da pasta seja "ambev", nessa camada são criados os processos responsáveis pela extrações que ocorrem com intervalo igual ou superior a 24 horas. Camada criada para processamento dos dados AMBEV, porém pode processar as tabelas da Bravium automaticamente se elas não tiverem sido processadas em um intervalo maior ou igual a 24 horas. Este processamento ocorre pelo glue.

* _403-processing_
    
    Nessa camada são criados quatro glue jobs responsáveis pelo processamento dos dados. Eles são criados nos arquivos bravium_glue_job.tf e ambev_glue_job.tf onde realizamos a chamada dos modulos.

    * CLIENTE-raw-to-cleaned-{workspace}
    * CLIENTE-cleaned-to-curated-{workspace}

    Além dos Glue Jobs temos os resources para criação das roles/policies utilizadas pelos jobs que se encontram no arquivo ```iam.tf```.

* _404-catalogs_

    Nessa camada são criados os crawlers responsáveis por catalogar os dados de cleaned e curated no Athena.
    Além dos crawlers temos os resources para criação das roles/policies necessários que se encontram no arquivo ```iam.tf```.

* _405-analytics_

    Nessa camada é criado um recurso lambda que é responsável por levar os dados do Athena para o Redshift. O processo é realizado criando external tables do bucket curated e posteriormente criando tabelas internas do Redshift baseadas nas external tables
    Além do lambda temos os resources para criação das roles/policies necessários que se encontram no arquivo ```iam.tf```.

Para preencher as variáveis para o provisionamento do serviço realizamos a passagem de alguns campos, eles são preenchidos a partir de variáveis vinda do Parameters Store e ```variables.tf```.

Para realizar o deploy desta layer é necessario acessarmos a pasta do recurso onde se encontra o arquivo ```main.tf``` e seguirmos os seguintes comandos de terraform.

    $ terraform init -backend-config="./etc/backend/{workspace}.conf"
    $ terraform workspace new {workspace}
    $ terraform workspace select {workspace}
    $ terraform apply -var-file="./etc/tfvars/{workspace}.tfvars"

Campo {workspace} deve ser substituído pelo workspace desejado sendo:

* dev - para conta de desenvolvimento
* prod - para conta de produção