"""Server-operator-only first Owner registration, never exposed over HTTP."""
import argparse
import getpass

from app import accounts


def main(argv=None):
    parser = argparse.ArgumentParser(description='Initialize the first SiteScout Owner account')
    parser.add_argument('--username', help='Owner username (asked if absent)')
    args = parser.parse_args(argv)
    if not accounts.configured():
        parser.error('Configure a private account database connection before initializing an Owner')
    username = args.username or input('First administrator username: ').strip()
    password = getpass.getpass('Administrator password (at least 12 characters): ')
    again = getpass.getpass('Confirm password: ')
    if password != again:
        parser.error('Passwords did not match; no account was created')
    try:
        with accounts.database() as db:
            accounts.migrate(db)
            accounts.setup(db, username, password)
    except accounts.AccountError as exc:
        parser.error(str(exc))
    print('Initial Owner account created. Further initial setup is closed.')


if __name__ == '__main__':
    main()
