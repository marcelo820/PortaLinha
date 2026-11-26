
from app import database
from app.main_window import run_app


def main():
    database.initialize_database()
    run_app()


if __name__ == "__main__":
    main()
