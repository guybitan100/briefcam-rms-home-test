import argparse
import xml.etree.ElementTree as ET


def main():
    p = argparse.ArgumentParser()
    p.add_argument('report')
    p.add_argument('--max-failures',type=int,default=0)
    p.add_argument('--min-tests',type=int,default=1)
    p.add_argument('--pytest-exit',type=int,required=True)
    args = p.parse_args()
    try:
        root = ET.parse(args.report).getroot()
        cases = root.findall('.//testcase')
        failures = sum(c.find('failure') is not None for c in cases)
        errors = sum(c.find('error') is not None for c in cases)
        skipped = sum(c.find('skipped') is not None for c in cases)
        executed = len(cases)-skipped
        passed = args.max_failures >= 0 and args.min_tests > 0 and args.pytest_exit in (0,1) and errors == 0 and executed >= args.min_tests and failures <= args.max_failures and (args.pytest_exit == 0 or failures > 0)
        print(f'executed={executed} failures={failures} errors={errors} skipped={skipped}; gate={"PASS" if passed else "FAIL"}')
        return 0 if passed else 1
    except (OSError, ET.ParseError) as exc:
        print(f'Invalid report: {exc}')
        return 2

if __name__ == '__main__':
    raise SystemExit(main())
