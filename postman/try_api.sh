#!/usr/bin/env bash
# Walks through the API with curl: health, customer sign-up/login/logout,
# studio sign-up/login/upload, and the public movie list.
#
#   postman/try_api.sh                       # against the local docker app
#   BASE_URL=http://localhost:8765/api/experimental postman/try_api.sh
#
# Needs: curl, jq. Writes nothing except two temporary cookie jars.
set -u

BASE="${BASE_URL:-http://localhost:3000/api/experimental}"
PASSWORD="${PASSWORD:-a-Str0ng-passw0rd}"
N="$(date +%s)"
CUSTOMER_JAR="$(mktemp)"; STUDIO_JAR="$(mktemp)"
trap 'rm -f "$CUSTOMER_JAR" "$STUDIO_JAR"' EXIT

step() { printf '\n\033[1m== %s\033[0m\n' "$*"; }

# call JAR METHOD PATH [JSON_BODY]  -> prints "<status>" then the body
call() {
  local jar="$1" method="$2" path="$3" body="${4:-}"
  local csrf; csrf="$(awk '$6=="csrftoken"{print $7}' "$jar")"
  local args=(-s -b "$jar" -c "$jar" -X "$method" -H "X-CSRFToken: $csrf"
              -o /tmp/try_api_body.$$ -w '%{http_code}')
  [ -n "$body" ] && args+=(-H 'Content-Type: application/json' -d "$body")
  local code; code="$(curl "${args[@]}" "$BASE/$path")"
  echo "HTTP $code  $method /$path"
  jq . /tmp/try_api_body.$$ 2>/dev/null || cat /tmp/try_api_body.$$
  rm -f /tmp/try_api_body.$$
}

step "Health";                          call "$CUSTOMER_JAR" GET health/
step "Public movie list (page 1)";      call "$CUSTOMER_JAR" GET "movies/?page_size=3"
step "Filters: hindi, newest first";    call "$CUSTOMER_JAR" GET "movies/?language=hindi&ordering=-release_date&page_size=2"
step "Invalid filter -> 400";           call "$CUSTOMER_JAR" GET "movies/?actor=abc"

step "Register a customer"
call "$CUSTOMER_JAR" POST auth/register/ \
  "{\"username\":\"cust$N\",\"email\":\"cust$N@example.com\",\"password\":\"$PASSWORD\"}"
step "Customer login";                  call "$CUSTOMER_JAR" POST auth/login/ "{\"username\":\"cust$N\",\"password\":\"$PASSWORD\"}"
step "Customer tries to upload -> 403"
call "$CUSTOMER_JAR" POST movies/ '{"title":"No","description":"x","release_date":"2026-03-01","duration_minutes":90,"language":"Hindi"}'
step "Customer logout";                 call "$CUSTOMER_JAR" POST auth/logout/

step "Register a studio (starts PENDING)"
call "$STUDIO_JAR" POST auth/register/studio/ \
  "{\"username\":\"studio$N\",\"email\":\"studio$N@example.com\",\"password\":\"$PASSWORD\",\"studio_name\":\"Moonlight Pictures\",\"legal_name\":\"Moonlight Pictures Pvt Ltd\",\"registration_number\":\"U12345\"}"
step "Studio login";                    call "$STUDIO_JAR" POST auth/login/ "{\"username\":\"studio$N\",\"password\":\"$PASSWORD\"}"
step "Studio uploads a movie -> 201, status DRAFT"
call "$STUDIO_JAR" POST movies/ \
  '{"title":"Moonlight Run","description":"A short film about a long night.","release_date":"2026-03-01","duration_minutes":98,"language":"Hindi","genre":"Drama","certificate":"UA","poster_url":"https://example.com/poster.jpg"}'
step "Upload with a bad body -> 400"
call "$STUDIO_JAR" POST movies/ '{"title":"","description":"x","release_date":"nope","duration_minutes":0,"language":"Hindi"}'
step "Studio logout";                   call "$STUDIO_JAR" POST auth/logout/

cat <<MSG

Done. The draft above is hidden from GET /movies/. To publish it, log in to the
Django admin with an ADMIN account:  $BASE/admin/
  Studios -> select the studio -> action "Verify selected studios"
  Movies  -> open the movie -> set Status to PUBLISHED
Then GET /movies/ lists it.
MSG
