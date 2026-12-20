# CareerBridge XAI — Docker Build & Run Makefile

IMAGE_NAME ?= careerbridge-xai
IMAGE_TAG  ?= latest
CONTAINER  ?= careerbridge-xai
PORT       ?= 8000

.PHONY: help build run run-d stop logs restart clean rebuild

help: ## Show available make targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

build: ## Build the Docker image
	docker build -t $(IMAGE_NAME):$(IMAGE_TAG) .

run: ## Run the container in the foreground (auto-removes on exit)
	docker run --rm --name $(CONTAINER) -p $(PORT):8000 $(IMAGE_NAME):$(IMAGE_TAG)

run-d: ## Run the container in detached mode (background)
	docker run -d --name $(CONTAINER) -p $(PORT):8000 $(IMAGE_NAME):$(IMAGE_TAG)
	@echo "CareerBridge XAI running at http://127.0.0.1:$(PORT)"

stop: ## Stop and remove the running container
	-docker stop $(CONTAINER)
	-docker rm $(CONTAINER)

logs: ## Follow logs from the running container
	docker logs -f $(CONTAINER)

restart: stop run-d ## Stop, remove, and restart the container in detached mode

clean: stop ## Stop container and remove the built Docker image
	-docker rmi $(IMAGE_NAME):$(IMAGE_TAG)

rebuild: build restart ## Rebuild image and restart container in detached mode