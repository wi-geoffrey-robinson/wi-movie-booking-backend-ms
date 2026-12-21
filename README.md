# wi-experimental-ms

A movie booking backend (Django + DRF) built to practise Redis and Kafka with
WorkIndia's internal adapters (`wiredisadapter`, `wikafkaadapter`).

> **Status: incomplete.** This is a learning project, not a finished product.
> See [What works and what doesn't](#what-works-and-what-doesnt) before relying on anything.

---

## What works and what doesn't

**Works**
- Accounts with session login: `auth/register/`, `auth/register/studio/`, `auth/login/`, `auth/logout/`.
- Roles on `User`: `CUSTOMER`, `STUDIO`, `ADMIN`. `ADMIN` is the Django admin account.
- `GET /movies/`: paginated (max 10 per page), filterable, cached in **Redis**.
- `POST /movies/`: a studio account uploads a movie. It is saved as `DRAFT`.
- **Kafka**: saving a studio sends a `studio_verified` message. The
  `movie_activation_worker` consumes it and publishes that studio's `DRAFT`
  movies once the studio is `VERIFIED`.
- Seed commands: `seed_movies` (26 public movies) and `seed_studio` (a studio
  account with 20 draft movies).

**Not done yet**
- Booking: the models exist (`Theatre`, `Screen`, `Seat`, `Show`, `Booking`,
  `BookingSeat`), but there are no endpoints. Seat holds and Redis locks are not built.
- Payments are not modelled.
- No studio API: studios are verified in the Django admin only.
- Cast and crew cannot be attached to an uploaded movie through the API.
- The worker does not clear the Redis movie cache, so newly published movies
  can take up to 5 minutes to appear in `GET /movies/`.
- Every studio save sends a Kafka message, not only verification. The worker
  ignores it unless the studio is `VERIFIED`.
- Kafka monitoring is off (`django_statsd` is not installed in the worker).
- The worker has no automated tests.

---

## Directory Structure
```
.
├── app                       # Django Project
├── movie_activation_worker   # Kafka consumer: publishes a verified studio's movies
├── build                     # Build scripts for staging and production
├── docker-compose.yml        # Local stack: app, worker, Kafka, Postgres, Redis, ...
├── JenkinsfileProd           # Jenkinsfile for Production
└── JenkinsfileStag           # Jenkinsfile for Staging
```
---

## Try it locally: Redis cache and Kafka

All URLs below are under `http://127.0.0.1:3000/api/experimental/`.
Paste the commands one line at a time. Don't paste comments: an interactive
zsh passes `# ...` text to the command as arguments.

### 1. Start everything and set up the database

```bash
make start env=local
docker exec experimental python manage.py migrate
docker exec -it experimental python manage.py createsuperuser
docker exec experimental python manage.py seed_movies
docker exec experimental python manage.py seed_studio
docker ps --format '{{.Names}}'
```

`make start` runs the whole compose stack, including the worker. You should see
`experimental`, `movie-activation-worker`, `local-kafka-1`, `local-postgres-1`
and `local-redis-1`. `seed_studio` prints the studio login (`moonlight`).

### 2. Test the Redis cache

Request the same page twice and look at the `X-Cache` header. The first request
is a `MISS` (read from Postgres), and the second is a `HIT` (read from Redis):

```bash
curl -s -o /dev/null -D - "http://127.0.0.1:3000/api/experimental/movies/?page=1" | grep -i x-cache
curl -s -o /dev/null -D - "http://127.0.0.1:3000/api/experimental/movies/?page=1" | grep -i x-cache
```

Look at what is stored in Redis:

```bash
docker exec local-redis-1 redis-cli --scan --pattern 'experimental:*movies:list*'
docker exec local-redis-1 redis-cli ZRANGE experimental:movies:list:freq 0 -1 WITHSCORES
```

- Each page is cached under `experimental:1:movies:list:<page_size>:<filters>:<page>`,
  where `<filters>` is `all` or a short hash of the query string. Pages expire after 5 minutes.
- `experimental:movies:list:freq` counts hits per page. When more than 50 pages
  are cached, the least-used one is evicted (LFU).
- Filters get their own cache entry. Try `?language=hindi` or `?ordering=-release_date`.

Check invalidation: edit any movie in the Django admin
(`/api/experimental/admin/`) and save it. The next `GET /movies/` is a `MISS` again.

If Redis is down, `GET /movies/` still works. It reads from Postgres every time.

### 3. Test Kafka (studio verified, then movies published)

Watch the worker in one terminal:

```bash
docker logs -f movie-activation-worker
```

It should log `starting StudioVerifiedConsumer` and no `Connection refused` lines.

Check the studio's movies are drafts:

```bash
docker exec local-postgres-1 psql -U postgres -d wiexperimentaldb -c "select s.name, s.status, m.status, count(*) from api_studio s join api_movie m on m.studio_id = s.id group by 1, 2, 3"
```

Then verify the studio:

1. Open `http://127.0.0.1:3000/api/experimental/admin/` and log in with your superuser.
2. Go to **Studios → Moonlight Pictures**. Set **Status** to **Verified** and click **Save**.
   The **Verify selected studios** action on the list page works too.
3. The worker logs `studio 1 verified: published 20 movie(s)`.
4. Run the `psql` command again: the movies are now `PUBLISHED`. They show in
   `GET /movies/` once the cached pages expire (up to 5 minutes).

See the raw messages on the topic:

```bash
docker exec local-kafka-1 /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic studio_verified --from-beginning --timeout-ms 10000
```

Each message looks like:

```json
{"payload": {"studio_id": "1"}, "message_type": "studio_verified", "timestamp": "2026-12-21 12:30:00"}
```

To run it again, set the studio back to **Pending**, upload or reset some movies
to `DRAFT`, then verify it again. A save on a `PENDING` or `SUSPENDED` studio
sends a message too, but the worker does nothing with it.

**If nothing happens**
- The worker logs `Connection refused`: in `docker-compose.yml`, the worker needs
  `KAFKA_BOOTSTRAP_SERVER=kafka:9092`, not `localhost`. Then recreate it with
  `COMPOSE_PROJECT_NAME=local docker-compose up -d --force-recreate movie-activation-worker`.
- The worker logs database errors: run `migrate` first (step 1).
- No message on the topic: check the Django logs with `docker logs experimental`.

### 4. Run the tests

```bash
make test
```

This runs pytest with the development settings, so the local Postgres and Redis
must be reachable. See `SETUP_INCONVENIENCES.md` for known setup problems.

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