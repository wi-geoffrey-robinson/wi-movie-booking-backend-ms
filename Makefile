.PHONY: help init test test-unit test-integration lint format run-merge-checks configure change-namespace build-image start logs runshell stop update-dataset

export LC_ALL=en_US.UTF-8
export LANG=en_US.UTF-8
export LC_TYPE=en_US.UTF-8

help:
	@echo "Makefile for wi-experimental-ms"
	@echo "\033[33;36m"
	@echo "init			Install required packages."
	@echo "test			Run all tests"
	@echo "test-unit		Run unit tests only"
	@echo "test-integration	Run integration tests only"
	@echo "lint			Run flake8 linter"
	@echo "format			Run black formatter"
	@echo "run-merge-checks	Run all checks (format, lint, test)"
	@echo "configure		Configures AWS CLI and updates kubeconfig for the EKS cluster"
	@echo "change-namespace	Change the current context to the provided namespace"
	@echo "build-image		Build docker image"
	@echo "start			Start the application"
	@echo "logs			Show logs"
	@echo "runshell		Run django shell"
	@echo "stop			Stop the application"

init:
	pip3 install pre-commit==2.11.1
	pip install -r app/requirements/development.txt --extra-index-url http://admin:admin@pypi.workindia.in:8081/simple/ --trusted-host pypi.workindia.in
	pre-commit install

test:
	cd app && python -m pytest api/tests/ -v

test-unit:
	cd app && python -m pytest api/tests/unit/ -v

test-integration:
	cd app && python -m pytest api/tests/integration/ -v

lint:
	flake8 .

format:
	black .

run-merge-checks:
	@echo "Formatting code..."
	$(MAKE) format
	@echo "Running lint check..."
	$(MAKE) lint || exit 1
	@echo "Running tests..."
	$(MAKE) test || exit 1
	@echo "All merge checks passed!"

configure:
	@echo "This command is deprecated."
	@echo "Please run 'make configure' inside wi-localsetup repository."

# Changes the current context to the provided namespace
change-namespace:
ifeq ($(namespace),)
	@echo ""
	@echo "❌ Namespace not provided!"
	@echo ""
	@echo "👉 Usage:"
	@echo "    make change-namespace namespace=<namespace>"
	@echo ""
	@echo "ℹ️ Example:"
	@echo "    make change-namespace namespace=my-namespace"
	@exit 1
endif
	devspace use namespace $(namespace)

# Builds the docker image for local or devspace(staging) environment
cachebust ?= false
build-image:
ifeq ($(env),local)
	@echo ""
	@echo "🔨 Building image for the local environment..."
	@./build/build.sh local $(cachebust)
	@echo "✅ Image built successfully!"
	@echo ""
	@echo "👉 Next step: Run 'make start env=local' to start the application."
else ifeq ($(env),devspace)
	@echo "🔨 Building image for namespace: '$(shell kubectl config view --minify --output 'jsonpath={..namespace}')'..."
	@./build/build.sh devspace $(shell kubectl config view --minify --output 'jsonpath={..namespace}') $(cachebust)
	@echo ""
	@echo "✅ Image built successfully!"
	@echo ""
	@echo "👉 Next step: Run 'make start env=devspace' to start the application."
else
	@echo ""
	@echo "❌ Invalid environment provided!"
	@echo ""
	@echo "👉 Usage:"
	@echo "    make build-image env=local"
	@echo "    make build-image env=devspace"
	@echo ""
	@echo "ℹ️ Example:"
	@echo "    make build-image env=devspace"
endif

# Starts the application in local or devspace(staging) environment
start:
ifeq ($(env),local)
	@echo ""
	@echo "🔍 Checking if required ECR images exist locally..."
	@missing_images=0; \
	for service in mysql elasticsearch elasticsearch8 mongo postgres; do \
		image=$$(COMPOSE_PROJECT_NAME=local docker-compose config --services | grep -q "$$service" && COMPOSE_PROJECT_NAME=local docker-compose config --format json | jq -r ".services.$$service.image" 2>/dev/null || echo ""); \
		if [ -n "$$image" ] && [ "$$image" != "null" ]; then \
			if ! docker image inspect "$$image" >/dev/null 2>&1; then \
				echo "❌ Missing image: $$image"; \
				missing_images=1; \
			fi; \
		fi; \
	done; \
	if [ $$missing_images -eq 1 ]; then \
		echo "📥 Running 'make update-dataset' to pull missing images..."; \
		$(MAKE) update-dataset; \
		echo "✅ Images pulled successfully!"; \
	else \
		echo "✅ All required ECR images exist locally."; \
	fi
	@echo ""
	@echo "🚀 Starting local environment with Docker Compose..."
	@make build-image env=local
	@COMPOSE_PROJECT_NAME=local docker-compose up -d
	@echo "⏳ Waiting for Django server to start..."
	@echo ""
	@echo "🌐 Opening: http://localhost:3000/api/experimental/health/ once the application is ready."
	@echo ""
	@echo "🔍 Tip: Check logs with 'docker logs experimental' if it takes too long to start."
	@echo "🔍 Tip: Stream logs with 'make logs env=local'."
	@echo "🔍 Tip: Exec into the container with 'make runshell env=local'."
 
	@while ! docker logs experimental 2>&1 | grep -q "Starting development server at"; do \
		sleep 3; \
	done

	@if command -v xdg-open &> /dev/null; then \
		xdg-open "http://localhost:3000/api/experimental/health/"; \
	elif command -v open &> /dev/null; then \
		open "http://localhost:3000/api/experimental/health/"; \
	fi
else ifeq ($(env),devspace)
	@echo "🚀 Starting DevSpace environment..."
	@devspace dev
else
	@echo ""
	@echo "❌ Invalid environment provided!"
	@echo "👉 Usage:"
	@echo "    make start env=local"
	@echo "    make start env=devspace"
	@echo ""
	@echo "ℹ️ Example for DevSpace:"
	@echo "    make start env=devspace"
endif

# Stops the application in local environment
stop:
	COMPOSE_PROJECT_NAME=local docker-compose down

logs:
ifeq ($(env),local)
	@docker logs experimental -f
else ifeq ($(env),devspace)
	@devspace logs -f --image-selector=472738512112.dkr.ecr.us-east-1.amazonaws.com/application/wi-experimental-ms
else
	@echo ""
	@echo "❌ Invalid environment provided!"
	@echo ""
	@echo "👉 Usage:"
	@echo "    make logs env=local"
	@echo "    make logs env=devspace"
	@echo ""
	@echo "ℹ️ Example:"
	@echo "    make logs env=devspace"
endif

runshell:
ifeq ($(env),local)
	@docker exec -it experimental bash
else ifeq ($(env),devspace)
	@devspace enter --image-selector=472738512112.dkr.ecr.us-east-1.amazonaws.com/application/wi-experimental-ms
else
	@echo ""
	@echo "❌ Invalid environment provided!"
	@echo ""
	@echo "👉 Usage:"
	@echo "    make runshell env=local"
	@echo "    make runshell env=devspace"
	@echo ""
	@echo "ℹ️ Example for DevSpace:"
	@echo "    make runshell env=devspace"
endif

update-dataset:
	@aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin 472738512112.dkr.ecr.us-east-1.amazonaws.com
	@COMPOSE_PROJECT_NAME=local docker-compose pull mysql elasticsearch elasticsearch8 mongo postgres
