"""Validate the curated scientific base without Django setup or paid calls."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apps.assistant.scientific_audit import audit_scientific_base


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, help='Original ARTIGOS.zip; also checks PDF hashes and quoted passages.')
    parser.add_argument('--json', action='store_true', help='Machine-readable report.')
    args = parser.parse_args()
    report = audit_scientific_base(archive=args.archive)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for item in report['articles']:
            print(f"{item['id']}: {item['evidencias']} evidências, {item['pendentes']} pendentes, {item['trechos_conferidos']} trechos conferidos")
        print(f"Total: {report['evidence_count']} evidências. Conferência dos PDFs: {report['source_checked']}.")
        for error in report['errors']:
            print('ERRO:', error)
        print('Conferência textual não constitui aprovação científica.')
        print('OK' if not report['errors'] else 'FALHOU')
    return 1 if report['errors'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
