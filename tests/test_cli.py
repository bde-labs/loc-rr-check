import subprocess
import sys
import unittest

from loc_rr_check.cli import validate

CLEAN = ('latitude: 12 30 15.250 N\nlongitude: 45 10 5.500 W\n'
         'altitude: 100.50\nsize: 30.00\nhoriz: 200.00\nvert: 10.00\n')
FAILING = ('latitude: 12 30 0.000 N\nlongitude: 45 10 0.000 W\n'
           'altitude: 10.00\nsize: 1.50\nhoriz: 10000.00\nvert: 10.00\nerror bad-size\n')


class ValidationTests(unittest.TestCase):
    def check_line(self, line, status=0, includes=()):
        output, actual = validate(line.encode())
        self.assertEqual(actual, status, (line, output))
        for expected in includes:
            self.assertIn(expected + '\n', output)
        return output

    def test_samples(self):
        for path, expected, status in [('samples/clean.txt', CLEAN, 0), ('samples/failing.txt', FAILING, 1)]:
            with open(path, 'rb') as sample:
                self.assertEqual(validate(sample.read()), (expected, status))

    def test_encoding_and_line_priority(self):
        for data, error in [(b'A' * 2049, 'too-large'), (b'A' * 2048, 'bad-shape'),
                            (b'\xff\n\n', 'bad-encoding'), (b'x\n\0', 'bad-encoding'),
                            (b'x\n\n', 'extra-line')]:
            self.assertEqual(validate(data), ('error ' + error + '\n', 1))
        line = b'LOC 12 30 15.250 N 45 10 5.500 W 100.50m 30m 200m 10m'
        for ending in (b'\n', b'\r\n', b'\r'):
            self.assertEqual(validate(line + ending), (CLEAN, 0))

    def test_shape(self):
        lines = ['', 'LOC', 'KOC 10 N 20 E 1', '10\fN 20 E 1', '10\vN 20 E 1',
                 '10\u2028N 20 E 1', '10 N 20 E 1 m', '10 N 20 E 1M', '10 N 20 E +1',
                 '10 N 20 E 1 1 1 1 1', '10 N 20 E 1 ;', '( 10 N 20 E 1',
                 'LOC LOC 10 N 20 E 1', 'loc3 10 N 20 E 1', '12345678901 N 20 E 1',
                 '١ N 20 E 1', '1.1234567 N 20 E 1', '1. N 20 E 1', '.1 N 20 E 1',
                 'alfa.example. 3600 IN LOC 10 N 20 E 1']
        for line in lines:
            with self.subTest(line=line):
                self.assertEqual(self.check_line(line, 1), 'error bad-shape\n')

    def test_separators_and_missing_tokens(self):
        tail = '12 30 15.250 N 45 10 5.500 W 100.50m 30m 200m 10m'
        for line in ('LOC  ' + tail, 'LOC\t' + tail.replace(' ', '\t')):
            self.assertEqual(self.check_line(line), CLEAN)
        for line in (' ', '10', '10 N', '10 N 20', '10 N 20 E',
                     '10 N 20 E 1 2 3 4 5'):
            self.assertEqual(self.check_line(line, 1), 'error bad-shape\n')
        self.check_line('10 0 0 N 20 0 0 E 5', includes=['size: 1.00', 'horiz: 10000.00', 'vert: 10.00'])

    def test_coordinates(self):
        cases = [('91 0 0 N 20 E 1', 'error bad-latitude'),
                 ('10 N 181 E 1', 'error bad-longitude'), ('10 60 0 N 20 E 1', 'error bad-latitude'),
                 ('10 0 60 N 20 E 1', 'error bad-latitude'), ('10.5 N 20 E 1', 'latitude: 10.500 0 0.000 N'),
                 ('10 15.250 N 20 E 1', 'latitude: 10 15.250 0.000 N'),
                 ('10 0 0.0001 N 20 E 1', 'latitude: 10 0 0.0001 N'),
                 ('10 n 20 e 1', 'error bad-longitude'), ('12 m 34 E 10m', 'error bad-latitude'),
                 ('12 N 34 M 10', 'error bad-longitude')]
        for line, expected in cases:
            self.check_line(line, 1, [expected])
        for line in ['90 59 59.999 N 180 59 59.999 E -100000.00m',
                     '10 0 59.9990 N 20 E 1', '42 54 N 71 18 W -24m',
                     '42 21 54 N 71 06 18 W -24m 30m', '42 21 43.952 N 71 5 6.344 W -24m 1m 200m',
                     '52 14 05 N 00 08 50 E 10m', '32 7 19 S 116 2 25 E 10m',
                     '42 21 28.764 N 71 00 51.617 W -44m 2000m']:
            self.check_line(line)
        self.check_line('LOC 007 00 00 N 008 00 00 E 010m', includes=['latitude: 7 0 0.000 N', 'longitude: 8 0 0.000 E'])

    def test_meters(self):
        for value in ['42849672.95', '-100000.00', '1.5', '-0.00']:
            self.check_line('0 N 0 E ' + value)
        for value in ['42849672.96', '-100000.01', '10.001']:
            self.check_line('0 N 0 E ' + value, 1, ['error bad-altitude'])
        for value in ['0', '-0m', '0.01m', '30m', '90m', '100m', '90000000']:
            self.check_line('10 N 20 E 1 ' + value)
        for value in ['1.5m', '15m', '12m', '-1m']:
            self.check_line('10 N 20 E 1 ' + value, 1, ['error bad-size'])
        self.check_line('10 N 20 E 1m 1m 1.5m', 1, ['error bad-horiz'])
        self.check_line('10 N 20 E 1m 1m 1m 1.5m', 1, ['error bad-vert'])
        self.check_line('0 0 0 S 0 0 0 W 0m 0m 0m 0m', includes=['altitude: 0.00', 'size: 0.00', 'horiz: 0.00', 'vert: 0.00'])
        self.check_line('LoC 10 N 20 E 1', includes=['altitude: 1.00', 'size: 1.00', 'horiz: 10000.00', 'vert: 10.00'])

    def test_findings_order(self):
        output = self.check_line('91 N 181 E 10.001 1.5m -1m 15m', 1)
        self.assertEqual(output.splitlines()[6:], ['error bad-latitude', 'error bad-longitude', 'error bad-altitude', 'error bad-size', 'error bad-horiz', 'error bad-vert'])


class CommandTests(unittest.TestCase):
    def run_cli(self, args, data=None, module='loc_rr_check'):
        return subprocess.run([sys.executable, '-B', '-m', module] + args, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def test_help_and_usage(self):
        for flag in ('-h', '--help'):
            result = self.run_cli([flag])
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b'usage: loc-rr-check <file>\n', b''))
        for args in ([], ['a', 'b'], ['--bad'], [''], ['-'], ['a\nb'], ['a\rb']):
            result = self.run_cli(args)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b'loc-rr-check: usage error\n'))
        # Operating systems reject NUL in process arguments; exercise the argument check directly.
        code = "import sys; from loc_rr_check.cli import main; sys.argv=['loc-rr-check', 'a\\0b']; main()"
        result = subprocess.run([sys.executable, '-B', '-c', code], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b'loc-rr-check: usage error\n'))

    def test_unreadable(self):
        for path in ('samples/missing.txt', 'samples'):
            result = self.run_cli([path])
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b'loc-rr-check: unreadable\n'))

    def test_modules_and_pipe(self):
        for path, expected, status in [('samples/clean.txt', CLEAN, 0), ('samples/failing.txt', FAILING, 1)]:
            for module in ('loc_rr_check', 'loc_rr_check.cli'):
                result = self.run_cli([path], module=module)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (status, expected.encode(), b''))
        for data, expected in [(b'\xff\n\n', b'error bad-encoding\n'), (b'a\n\0', b'error bad-encoding\n'),
                               (b'LOC 12 30 15.250 N 45 10 5.500 W 100.50m 30m 200m 10m\r\n', CLEAN.encode())]:
            result = self.run_cli(['/dev/fd/0'], data)
            self.assertEqual((result.stdout, result.stderr), (expected, b''))


if __name__ == '__main__':
    unittest.main()
