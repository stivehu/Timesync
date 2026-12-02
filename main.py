#!/usr/bin/env python


import argparse
import os

# környezeti változóban, nem argumentumban: a parancssor a `ps` kimenetében mindenkinek látszik
PASSWORD_ENVIRONMENT_VARIABLE = 'TIMESYNC_PASSWORD'


def parse_arguments():
    parser = argparse.ArgumentParser(description='Time synchronization client/server')
    parser.add_argument('--type', type=str, choices=['client', 'server'], help='application type')
    parser.add_argument('--host', type=str, help='server IP address', default="localhost")
    parser.add_argument('--port', type=int, help='server port', default=99)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_arguments()
    password = os.environ.get(PASSWORD_ENVIRONMENT_VARIABLE, '')
    if args.type == 'client':
        # Kliens működés
        if not (args.host and args.port):
            print('Kliens üzemmód használatához meg kell adni a --host és --port opciókat.')
        else:
            from src.TimeClient import TimeClient

            timeClient = TimeClient(args.host, args.port, password)
            timeClient.run()
            if timeClient.error:
                print(timeClient.error)
    elif args.type == 'server':
        from src.TimeServer import TimeServer

        if not password:
            print(f'A közös jelszót a {PASSWORD_ENVIRONMENT_VARIABLE} környezeti változóban kell megadni.')
        else:
            timeServer = TimeServer(args.host, args.port, password)
            timeServer.run()
    else:
        print('Nem megfelelő opció. Az opciók: --type [client, server] --host [IP-cím] --port [szám]')
