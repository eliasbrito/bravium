# 200 - Storage Layer #

Layer responsável pelo deploy das camadas de armazenamento (persistência) de dados. 

### Recursos criados ###

* _201-s3-logging_
    
    Fará a criação do bucket de logs do projeto. Todos os recursos criados e processamentos executados armazenam logs neste bucket.

* _202-dynamodb_
    
    Fará a criação de uma tabela dynamodb que receberá os parâmetros de controle de processamento do data lake.

* _203-s3-buckets_
    
    Fará a criação dos buckets de raw, cleaned e curated do data lake, além do bucket de support para armazenamentos temporário, como por exemplo as queries do Athena.

* _204-redshift_
    
    Fará a criação de um cluster redshift que receberá os dados processados da camada curated do data lake.

* _205-redshift-config_
    
    Fará a criação de configurações do redshift como schedules para pausar e reiniciar o serviço, além de roles e policies necessárias.

Para preencher as variáveis para o provisionamento do serviço realizamos a passagem de alguns campos, eles são preenchidos a partir de variáveis vinda do Parameters Store e ```variables.tf```.

Para realizar o deploy desta layer é necessario acessarmos a pasta do recurso onde se encontra o arquivo ```main.tf``` e seguirmos os seguintes comandos de terraform.
	
    $ terraform init -backend-config="./etc/backend/{workspace}.conf"
    $ terraform workspace new {workspace}
    $ terraform workspace select {workspace}
    $ terraform apply -var-file="./etc/tfvars/{workspace}.tfvars"

Campo {workspace} deve ser substituído pelo workspace desejado sendo:

* dev - para conta de desenvolvimento
* prod - para conta de produção