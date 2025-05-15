# Bravium Data Lake #

## **1 - Purpose**

This project has a set of modules for creating the infrastructure of a DataLake. Among these modules we have the following resources:

* Network configuration
* Storage Layer
* Integration Layer
* Processing Layer
* Ocherstration Layer
* Observability Layer 

The modules are capable of loading multiple resources into DataLake, removing the complexity of uploading individual resources, and only need to pass a few parameters to create the resources. 

## 2 - Reference Architecture
![alt text](arquitetura_datalake.png)

## 3 - How to use

Each layer should be deployed in the following order to ensure interdependences

	000-backend

	100-network-layer
		101-network
		102-security-groups

	200-storage-layer
		201-s3-logging
		202-s3-buckets
		203-dynamodb
		204-redshift
		205-redshift-config

	300-integration-layer
		301-sns
		303-reverse-proxy

	400-processing-layer
		401-lambda
		402-extractions
			001-bravium
			002-ambev
		403-processing
		404-catalog
		405-analytics

	500-orchestration-layer
		501-stepfunctions
		502-eventbridge

	600-observability-layer
		601-db-secret
		602-volume-efs
		603-database-rds
		604-service-ecs
		605-load-balancer
		606-iam-user

Use the terraform commands do deploy the infrastructure

### Backend
$ terraform init

$ terraform apply

The backend deployment should only be done the first time a new account is used.

### Layer configuration files

It must be ensured that the backend files and tfvars in the etc folder of each layer of the project are created and configured for the desired environment, especially if it is a new environment.

The file env.conf inside the folder layer/sub-layer/etc/backend

The file <env>.conf inside the folder layer/sub-layer/etc/backend

	Bucket = State bucket created when deploying the project backend in the account you are trying to deploy to.

	Key = Key that will be used to separate the terraform state within the state bucke

	Region = Region where the deployment should be performed and where the backend is located.

The file <env>.tfvars inside the folder layer/sub-layer/etc/tfvars specifies the environmet variables for that layer.

### Layer deploy

#### Deployment must be performed following the logical order of the project structure by executing the following Terraform commands:

	$ terraform init -backend-config="./etc/backend/<env>.conf"
	$ terraform workspace new <env>
	$ terraform workspace select <env>
	$ terraform apply -var-file="./etc/tfvars/<env>.tfvars"

## 4 - Important Notes
#### Unexpected changes during plan and apply

Use terraform plan before apply

Make sure the terraform workspace is set correctly

## 5 - Requirements
[More details Terraform](https://developer.hashicorp.com/terraform/intro)

| Name | Version |
|------|---------|
| <a name="requirement_terraform"></a> [terraform](#requirement\_terraform) | >= 1.8.5 |
| <a name="requirement_aws"></a> [aws-cli](#requirement\_aws) | >= 2.22.28 |

More details for instalation of Terraform:
[Install Terraform](https://developer.hashicorp.com/terraform/downloads)

## Providers

| Name | Version |
|------|---------|
| <a name="provider_aws"></a> [aws](#provider\_aws) | >= 4.0.0 |
