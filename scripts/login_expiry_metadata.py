"""Show only allowlisted login expiry metadata; never materialize credential/token string values."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


class ExpiryReader:
    """Streaming JSON reader: retain keys and explicit expiry fields, discard all other values."""
    EXPIRIES = {('accessToken', 'expiresAt'), ('expiresAt',), ('sessionExpiresAt',),
                ('refreshTokenExpiresAt',), ('refreshToken', 'expiresAt')}

    def __init__(self, stream):
        self.stream = stream
        self.char = stream.read(1)
        self.expiries = {}
        self.refresh_present = False

    def advance(self):
        self.char = self.stream.read(1)

    def space(self):
        while self.char and self.char.isspace():
            self.advance()

    def string(self, retain=False):
        if self.char != '"':
            raise ValueError('Invalid metadata structure')
        self.advance()
        data = [] if retain else None
        while self.char and self.char != '"':
            char = self.char
            self.advance()
            if char == '\\':
                if retain:
                    data.append(char)
                char = self.char
                self.advance()
            if retain:
                data.append(char)
                if len(data) > 128:
                    raise ValueError('Unexpected metadata length')
        if self.char != '"':
            raise ValueError('Incomplete metadata')
        self.advance()
        return json.loads('"' + ''.join(data) + '"') if retain else None

    def value(self, path=()):
        self.space()
        if self.char == '{':
            self.advance()
            self.space()
            if self.char == '}':
                self.advance()
                return
            while True:
                key = self.string(True)
                self.space()
                if self.char != ':':
                    raise ValueError('Invalid metadata structure')
                self.advance()
                if not path and key == 'refreshToken':
                    self.refresh_present = True
                self.value(path + (key,))
                self.space()
                if self.char == '}':
                    self.advance()
                    return
                if self.char != ',':
                    raise ValueError('Invalid metadata structure')
                self.advance()
                self.space()
        elif self.char == '[':
            self.advance()
            self.space()
            while self.char != ']':
                self.value(path + ('[]',))
                self.space()
                if self.char == ',':
                    self.advance()
                elif self.char != ']':
                    raise ValueError('Invalid metadata structure')
            self.advance()
        elif self.char == '"':
            retain = path in self.EXPIRIES
            value = self.string(retain)
            if retain:
                parsed = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
                if parsed.tzinfo is None:
                    raise ValueError('Expiry timezone unavailable')
                self.expiries['.'.join(path)] = parsed.astimezone(dt.timezone.utc).isoformat()
        else:
            while self.char and self.char not in ',}] \t\r\n':
                self.advance()


def main():
    result = subprocess.run(['aws', 'configure', 'get', 'login_session', '--profile', 'tcss562-dev'],
                            capture_output=True, text=True, timeout=30)
    session = result.stdout.strip()
    if result.returncode or session != 'arn:aws:iam::803964124311:user/tlq-dev':
        raise ValueError('Expected login provider not confirmed')
    directory = Path(os.path.expandvars(os.path.expanduser(
        os.environ.get('AWS_LOGIN_CACHE_DIRECTORY', '~/.aws/login/cache'))))
    cache = directory / (hashlib.sha256(session.encode()).hexdigest() + '.json')
    with cache.open(encoding='utf-8') as stream:
        reader = ExpiryReader(stream)
        reader.value()
        reader.space()
        if reader.char:
            raise ValueError('Unexpected trailing cache data')
    now = dt.datetime.now(dt.timezone.utc)
    refresh_expiries = {k: v for k, v in reader.expiries.items() if k != 'accessToken.expiresAt'}
    print(json.dumps({'profile': 'tcss562-dev', 'provider': 'login_session',
        'checkedAtUtc': now.isoformat(), 'expiryMetadata': reader.expiries,
        'refreshTokenFieldPresent': reader.refresh_present,
        'twoHourRefreshWindowProven': bool(refresh_expiries) and all(
            dt.datetime.fromisoformat(value) - now >= dt.timedelta(hours=2) for value in refresh_expiries.values()),
        'note': 'Access credential expiry is not refresh-session expiry. Re-login immediately before the round if a two-hour refresh window is not proven.'}, indent=2))


if __name__ == '__main__':
    try:
        main()
    except Exception:
        print('Login expiry metadata unavailable; re-login before the round. No credential values were printed.', file=sys.stderr)
        sys.exit(1)
