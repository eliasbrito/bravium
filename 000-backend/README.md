# 000 - Backend #
Layer responsável pela criação do S3 de backend para armazenar o state das camadas do terraform.
Obs.: Somente deve ser executada uma única vez, no setup da conta aws.

### Recursos criados ###

Para realizar o deploy desta layer é necessario seguirmos os seguintes comandos de terraform.

    $ terraform init
    $ terraform apply
