# Contributing to the Tutoring Platform

First off, thanks for taking the time to contribute! 🎉

All types of contributions are encouraged and valued. See the [Table of Contents](#table-of-contents) for different ways to help and details about how this project handles them. Please make sure to read the relevant section before making your contribution. It will make it a lot easier for us maintainers and smooth out the experience for all involved.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Branching and Commits](#branching-and-commits)
- [Running Tests](#running-tests)
- [Linting](#linting)
- [Migrations](#migrations)
- [Security and Secrets](#security-and-secrets)
- [Submitting a Pull Request](#submitting-a-pull-request)

## Code of Conduct

This project and everyone participating in it is governed by the
[Code of Conduct](CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code. Please report unacceptable behavior.

## Getting Started

1.  **Fork the repository** and clone your fork.
2.  **Set up the backend:**

    ```bash
    cd backend
    python -m venv venv
    source venv/bin/activate  # On Windows use `venv\Scripts\activate`
    pip install -r requirements.txt
    ```

3.  **Set up the environment:**

    Copy `.env.example` to `backend/.env` and fill in the required secrets. **Do not commit the `.env` file.**

4.  **Set up the database:**

    ```bash
    createdb tutoring_platform
    python manage.py makemigrations
    python manage.py migrate
    ```

5.  **Create a superuser:**

    ```bash
    python manage.py createsuperuser
    ```

## Branching and Commits

-   Work on feature branches created from the `main` branch.
-   Use clear and descriptive commit messages.
-   Keep your commits small and focused.

## Running Tests

To run the backend tests, use `pytest`:

```bash
cd backend
pytest
```

## Linting

This project uses `flake8` for linting. To run the linter:

```bash
cd backend
flake8 .
```

## Migrations

If you make changes to the database models, you'll need to create a new migration.

```bash
python manage.py makemigrations
python manage.py migrate
```

## Security and Secrets

**NEVER** commit secrets like API keys, passwords, or other sensitive data. Use environment variables for configuration. The `.env` file is ignored by Git for this reason.

If you accidentally commit a secret, you must invalidate it immediately and then remove it from the Git history.

## Submitting a Pull Request

1.  Push your changes to your fork.
2.  Open a pull request against the `main` branch.
3.  Provide a clear description of your changes.
4.  Make sure all tests are passing.