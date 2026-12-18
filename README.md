# wi-experimental-ms

TODO: Add description

---

## Directory Structure
```
.
├── app                 # Django Project
├── build               # Build scripts for staging and production
├── JenkinsfileProd     # Jenkinsfile for Production
└── JenkinsfileStag     # Jenkinsfile for Staging
```
---

## app - Django Project

### Prerequisites

- Before deploying this on staging or production for the first time, create ECR repo as given in the [documentation](https://workindia-tech.atlassian.net/wiki/spaces/WI/pages/997720143/ECR#CI%2FCD).

- Familiarize yourself with the development commands here, https://workindia-tech.atlassian.net/wiki/spaces/MFS/pages/1549172798/How+to+use+the+new+local+staging+development+Devspace

- Docker Desktop from https://www.docker.com/products/docker-desktop

- Make sure you have cloned the repo "wi-localsetup" from [here](https://bitbucket.org/workindiaweb/wi-localsetup/) and run the command "make init" to install necessary dependencies.

- How to update Consul? [here](https://workindia-tech.atlassian.net/l/cp/eBgUZ3zu)

### Install dependencies

```bash
make init
```

### Configure AWS credentials, kubeconfig for EKS, and namespace for devspace

If doing only local development, you need not run the following command. This command is for setting up the devspace environment.

```bash
make configure namespace=<namespace>
```

### Build the docker images

#### Local
```bash
make build-image env=local [cachebust=true]
```

#### Devspace
```bash
make build-image env=devspace namespace=<namespace> [cachebust=true]
```

### Run the application

To explicitly set namespace for devspace, run the following command:
```bash
devspace use namespace <namespace>
```

#### Local
```bash
make start env=local
```

#### Devspace

```bash
make start env=devspace
```

You can check the health checkpoint at: [http://api.__namespace__.staging-k8.wrkind.com/api/experimental/health/](http://api.__namespace__.staging-k8.wrkind.com/api/experimental/health/)

To stop the application locally, run the following command:
```bash
make stop
```

### Check logs

#### Local

```bash
make logs env=local
```

#### Devspace

```bash
make logs env=devspace namespace=<namespace>
```

### Exec into the container

#### Local

```bash
make runshell env=local
```

#### Devspace

```bash
make runshell env=devspace namespace=<namespace>
```

### Stop the application

#### Local

```bash
make stop
```

---

## build - Build Scripts

`build.sh` is used to build the docker images for both staging and production.

Further documentation provided inside the file.

`stag_k8_template.yml`: Kubernetes resources to deploy on staging

`devspace_k8_template.yml`: Kubernetes resources to deploy on staging

`docker-compose.yml`: Docker Compose file for local development

`prod_values.yml`: Kubernetes values using Helm Chart to deploy on production

`devspace.yaml`: Devspace configuration for local development

---