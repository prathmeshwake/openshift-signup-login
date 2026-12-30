# OpenShift Signup/Login Demo

Flask + HTML/CSS + MySQL 8.4. Passwords are stored using Werkzeug password hashes.

## Required environment
App: `FLASK_SECRET_KEY`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`
MySQL init: `MYSQL_ROOT_PASSWORD`, `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`

## Container
The Dockerfile listens on port 8080. MySQL is internal-only; expose only the web service.

## OpenShift
Apply `k8s/mysql-pvc.yaml`, then `k8s/mysql.yaml`. Create `authdemo-db-secret` before applying MySQL.
Build this repository with the Docker strategy and tag the output `authdemo:latest`.
Replace `PROJECT` in `k8s/app.yaml` with your OpenShift project name before applying it.
Create `authdemo-app-secret` before applying the web deployment.
