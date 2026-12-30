from argparse import ArgumentParser

from sqlmodel import Session

from application.core.database import database_engine
from application.features.dev.service import create_developer_token


def main():
    parser = ArgumentParser(description="Create a developer token")
    parser.add_argument("name", help="who or what will use the token")
    args = parser.parse_args()

    database_engine.echo = False
    with Session(database_engine) as session:
        token = create_developer_token(session, args.name)

    print("Developer token, save it now because only its hash is stored:")
    print(token)


if __name__ == "__main__":
    main()
