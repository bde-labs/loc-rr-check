"""Command-line validation of one LOC RDATA line."""

import sys


def number(token, signed=False, meter=False):
    if meter and token.endswith('m'):
        token = token[:-1]
    if signed and token.startswith('-'):
        token = token[1:]
    parts = token.split('.')
    return (len(parts) <= 2 and 1 <= len(parts[0]) <= 10
            and all('0' <= c <= '9' for c in parts[0])
            and (len(parts) == 1 or (1 <= len(parts[1]) <= 6
                 and all('0' <= c <= '9' for c in parts[1]))))


def scaled(token, places):
    """Return the exact scaled value, or None when it is not integral."""
    negative = token.startswith('-')
    if negative:
        token = token[1:]
    if token.endswith('m'):
        token = token[:-1]
    parts = token.split('.')
    fraction = parts[1] if len(parts) == 2 else ''
    if any(c != '0' for c in fraction[places:]):
        return None
    value = int(parts[0]) * (10 ** places) + int((fraction[:places] + '0' * places)[:places] or '0')
    return -value if negative else value


def formatted(token, places):
    value = scaled(token, places)
    if value is None:
        return token[:-1] if token.endswith('m') else token
    sign = '-' if value < 0 else ''
    value = abs(value)
    return '{}{}.{:0{}d}'.format(sign, value // (10 ** places), value % (10 ** places), places)


def coordinate(tokens, position, limit, hemispheres):
    values = []
    while position < len(tokens) and len(values) < 3 and number(tokens[position]):
        values.append(tokens[position])
        position += 1
    if not values or position >= len(tokens):
        return None
    hemisphere = tokens[position]
    if len(hemisphere) != 1 or not ('A' <= hemisphere <= 'Z' or 'a' <= hemisphere <= 'z'):
        return None
    position += 1
    bad = hemisphere not in hemispheres
    output = []
    for index, token in enumerate(values):
        if index < 2:
            if '.' in token:
                bad = True
                output.append(formatted(token, 3))
            else:
                output.append(str(int(token)))
            if int(token.split('.')[0]) > (limit if index == 0 else 59):
                bad = True
        else:
            value = scaled(token, 3)
            if value is None or value > 59999:
                bad = True
            output.append(formatted(token, 3))
    while len(output) < 2:
        output.append('0')
    if len(output) < 3:
        output.append('0.000')
    return position, ' '.join(output + [hemisphere]), bad


def validate(data):
    if len(data) > 2048:
        return 'error too-large\n', 1
    try:
        line = data.decode('utf-8')
    except UnicodeDecodeError:
        return 'error bad-encoding\n', 1
    if '\0' in line:
        return 'error bad-encoding\n', 1
    if line.endswith('\r\n'):
        line = line[:-2]
    elif line.endswith(('\r', '\n')):
        line = line[:-1]
    if '\r' in line or '\n' in line:
        return 'error extra-line\n', 1
    tokens = line.replace('\t', ' ').split(' ')
    tokens = [token for token in tokens if token]
    if tokens and len(tokens[0]) == 3 and tokens[0].isascii() and tokens[0].lower() == 'loc':
        tokens = tokens[1:]
    lat = coordinate(tokens, 0, 90, 'NS')
    lon = coordinate(tokens, lat[0], 180, 'EW') if lat else None
    if not lon:
        return 'error bad-shape\n', 1
    meters = tokens[lon[0]:]
    if not 1 <= len(meters) <= 4 or not all(number(t, signed=True, meter=True) for t in meters):
        return 'error bad-shape\n', 1
    output = ['latitude: ' + lat[1], 'longitude: ' + lon[1]]
    findings = []
    if lat[2]:
        findings.append('error bad-latitude')
    if lon[2]:
        findings.append('error bad-longitude')
    names = ('altitude', 'size', 'horiz', 'vert')
    defaults = ('', '1.00', '10000.00', '10.00')
    for index, name in enumerate(names):
        if index >= len(meters):
            output.append(name + ': ' + defaults[index])
            continue
        token = meters[index]
        output.append(name + ': ' + formatted(token, 2))
        value = scaled(token, 2)
        if index == 0:
            bad = value is None or not -10000000 <= value <= 4284967295
        else:
            bad = value is None or not 0 <= value <= 9000000000
            if not bad and value:
                while value % 10 == 0:
                    value //= 10
                bad = value > 9
        if bad:
            findings.append('error bad-' + name)
    return '\n'.join(output + findings) + '\n', int(bool(findings))


def main():
    args = sys.argv[1:]
    if len(args) == 1 and args[0] in ('-h', '--help'):
        print('usage: loc-rr-check <file>')
        return
    if (len(args) != 1 or not args[0] or args[0].startswith('-')
            or any(c in args[0] for c in '\r\n\0')):
        print('loc-rr-check: usage error', file=sys.stderr)
        sys.exit(2)
    try:
        with open(args[0], 'rb') as source:
            data = source.read(2049)
    except (OSError, ValueError):
        print('loc-rr-check: unreadable', file=sys.stderr)
        sys.exit(2)
    output, status = validate(data)
    sys.stdout.write(output)
    sys.exit(status)


if __name__ == '__main__':
    main()
