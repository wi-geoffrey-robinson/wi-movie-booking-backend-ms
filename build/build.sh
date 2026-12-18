#!/usr/bin/env bash

# Build on staging,
#   ./build.sh staging namespace build-number
#
# Build on production,
#   ./build.sh production build-timestamp

set -e # Script fails if docker build fails (has edge cases)

if test -z "$1"
then
  echo "Please Enter A Build Flavour"
  exit
fi

if test "$1" != "local" && test "$1" != "devspace" && test "$1" != "staging" && test "$1" != "production"
then
  echo "Please Enter Correct Build Flavour"
  exit
fi

if test "$1" = "local"; then
  echo "Building image on Local"
  if test "$2" = true; then
    echo "Building with Cachebust"
    docker build --file ./app/DockerfileLocal -t wi-experimental-ms:local --build-arg CACHEBUST="$(date +%s)" --platform linux/amd64 ./app
  else
    docker build --file ./app/DockerfileLocal -t wi-experimental-ms:local --platform linux/amd64 ./app
  fi
elif test "$1" = "devspace"; then
  if test -z "$2"; then
    echo "Please Enter A Namespace Name"
    exit
  fi
  aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin 472738512112.dkr.ecr.us-east-1.amazonaws.com
  if test "$3" = true; then
    docker build --file ./app/DockerfileStag -t wi-experimental-ms:devspace-"$2" --platform linux/amd64 --build-arg CACHEBUST="$(date +%s)" ./app
  else
    docker build --file ./app/DockerfileStag -t wi-experimental-ms:devspace-"$2" --platform linux/amd64 ./app
  fi
  docker tag wi-experimental-ms:devspace-"$2" 472738512112.dkr.ecr.us-east-1.amazonaws.com/application/wi-experimental-ms:devspace-"$2"
  docker push 472738512112.dkr.ecr.us-east-1.amazonaws.com/application/wi-experimental-ms:devspace-"$2"

  cp build/devspace_k8_template.yml build/devspace_k8.yml
  sed -i -e "s/__namespace__/$2/g" build/devspace_k8.yml
elif test "$1" = "staging"
then
    if test -z "$2"
    then
    echo "Please Enter Namespace"
    exit
    fi
    aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin 472738512112.dkr.ecr.us-east-1.amazonaws.com
    if test "$4" = true; then
      docker build --file ./app/DockerfileStag -t wi-experimental-ms:staging-"$2"-"$3" --build-arg CACHEBUST="$(date +%s)" ./app
    else
      docker build --file ./app/DockerfileStag -t wi-experimental-ms:staging-"$2"-"$3" ./app
    fi
    docker tag wi-experimental-ms:staging-"$2"-"$3" 472738512112.dkr.ecr.us-east-1.amazonaws.com/application/wi-experimental-ms:staging-"$2"-"$3"
    docker push 472738512112.dkr.ecr.us-east-1.amazonaws.com/application/wi-experimental-ms:staging-"$2"-"$3"
else
    aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin 867657578464.dkr.ecr.us-east-1.amazonaws.com
    docker build --file ./app/DockerfileProd -t wi-experimental-ms:"$2" -t wi-experimental-ms:latest ./app
    docker tag wi-experimental-ms:"$2" 867657578464.dkr.ecr.us-east-1.amazonaws.com/application/wi-experimental-ms:"$2"
    docker tag wi-experimental-ms:latest 867657578464.dkr.ecr.us-east-1.amazonaws.com/application/wi-experimental-ms:latest
    docker push 867657578464.dkr.ecr.us-east-1.amazonaws.com/application/wi-experimental-ms:"$2"
    docker push 867657578464.dkr.ecr.us-east-1.amazonaws.com/application/wi-experimental-ms:latest
fi
echo "Prune Started"
# sudo docker system prune -f
echo "Prune Successful"

