# Getting Started with OpenPath RPI

**Author:** Neil Paul, Backend Developer, Fall 2026
**Original date:** December 8, 2026
**Last updated:** December 8, 2026

## Description

This is a quick guide and overview for setting up the development environment needed to contribute to the OpenPath RPI project.

## Project overview

**OpenPath RPI** is an accessibility-focused, open-source navigation project created within [RCOS](https://rcos.io/) at [Rensselaer Polytechnic Institute](https://www.rpi.edu/) in Troy, NY. The project addresses the need for better campus navigation and builds on the foundation of the previous [RPI-Atlas project](https://github.com/rgtdthrd/RPI-Atlas).

OpenPath RPI is a website compatible with computers and mobile devices. Users can enter their live GPS location, choose a start and destination (a campus building entrance), and choose to avoid routes with stairs. The website builds a route using manually collected and verified campus data, then displays the route with step-by-step directions.

The website also features an about page, an interactive map powered by [OpenStreetMap](https://www.openstreetmap.org/about) and [Leaflet](https://leafletjs.com/), zoom buttons, and a light/dark mode toggle.

Future plans include expanding the campus data beyond the current working area (a 0.08-mile radius around '86 Field), adding website features, improving screen-reader support, adding live construction and building-closure data, and improving stability and security.

## Tech stack

- **Frontend web app:** React, JavaScript, CSS, and Vite
- **Interactive map:** Leaflet and OpenStreetMap
- **Backend API:** Python, Django, and Django REST Framework
- **Data and routing format:** JSON
  - The pathfinding data is in [`data/`](./data).
  - [`paths.json`](./data/paths.json) stores edges. [`locations.json`](./data/locations.json) stores buildings, entrances, and path points.
- **Containerization:** Docker Desktop
  - Docker Desktop must be running before you start the Docker containers for local development.

## Directions

### 1. Install and configure Git and GitHub

You will need Git, a GitHub account, and access to the OpenPath RPI repository. Install Git for your operating system from [git-scm.com](https://git-scm.com/downloads), then sign in to GitHub in your browser. If GitHub prompts you to authenticate when you clone or push, follow its instructions; GitHub does not accept your account password for Git operations over HTTPS.

Set the name and email Git should record on your commits. Use the name and email associated with your GitHub account:

```sh
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

These settings apply to all repositories on your computer. To configure them for this repository only, omit `--global` and run the commands from the repository folder.

### 2. Clone the repository

Open a terminal (PowerShell on Windows, or Terminal on macOS/Linux), move to the folder where you keep code, and clone the repository:

```sh
git clone https://github.com/veronica-michelle/OpenPath-RPI.git
cd OpenPath-RPI
```

Cloning creates a local copy of the project. The `main` branch is the shared starting point; make your own branch before editing files.

### 3. Create a work branch

First, update your local `main` branch, then create a short, descriptive branch for your issue or task:

```sh
git switch main
git pull origin main
git switch -c issue-123-short-description
```

Replace `issue-123-short-description` with a name that describes your work, such as `fix-map-zoom`. Keep your changes on this branch so they can be reviewed in a pull request.

### 4. Start the app with Docker Compose

Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and start it. From the repository root (the `OpenPath-RPI` folder), run:

```sh
docker compose up --build
```

The first run downloads the base images and builds the project containers, so it may take a few minutes. Compose starts PostgreSQL, applies Django database migrations, and starts the backend and frontend. When the services are ready, open <http://localhost:5173> in your browser. The Django API is available at <http://localhost:8000>.

Leave the terminal running while you use the app. To stop the services, press **Ctrl+C** in that terminal. You can start them again later with `docker compose up`; use `docker compose up --build` after changing dependencies or Docker configuration. Your local database is stored in a Docker volume and is retained when you stop the services.

### 5. Make and review your changes

Edit the project files on your work branch. The frontend and backend source folders are mounted into their containers, so many code changes appear without rebuilding. Check the app in your browser and follow any relevant project instructions or issue acceptance criteria.

Before committing, review which files changed:

```sh
git status
git diff
```

### 6. Commit and push your branch

Stage the files you intend to include, commit with a brief message, and push your branch to GitHub:

```sh
git add path/to/changed-file
git commit -m "Describe the change"
git push -u origin issue-123-short-description
```

Use `git add .` only when you have reviewed `git status` and are sure all listed changes belong in the commit. On later updates to the same branch, use `git push`.

### 7. Open a pull request

On GitHub, open the OpenPath RPI repository. GitHub usually offers a **Compare & pull request** button for the branch you pushed; otherwise, choose **Pull requests > New pull request** and select your branch as the compare branch and `main` as the base branch.

Describe what changed, link the related issue, and note how you checked the change. Submit the pull request and respond to review feedback with additional commits pushed to the same branch. Wait for review and approval before merging into `main`; do not merge your own pull request unless the Project Lead approves it.

## Contribution instructions

1. Choose or receive a GitHub issue.
2. Create a branch for that issue.
3. Make and test your changes.
4. Commit your work with a clear message.
5. Push the branch to GitHub.
6. Open a pull request.
7. Wait for review before merging into `main`. Do not merge your own pull request unless the Project Lead approves it.
