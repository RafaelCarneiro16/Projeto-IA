"""Source-integrity regressions. Synthetic PDFs never enter the scientific base."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from apps.assistant.scientific_audit import audit_scientific_base, normalize_source
from tests.agent_fixtures import text_pdf


class ScientificProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.archive = self.root/'articles.zip'
        self.quote = 'Synthetic material for testing provenance without scientific claims.'
        pdf = text_pdf([self.quote])
        with ZipFile(self.archive,'w') as bundle:
            bundle.writestr('ARTIGOS/001.pdf',pdf)
        self.article = {
            'id':'ART-001',
            'fonte_documental':{
                'entrada_zip':'ARTIGOS/001.pdf','total_paginas_pdf':1,
                'sha256_zip':hashlib.sha256(self.archive.read_bytes()).hexdigest(),
                'sha256_pdf':hashlib.sha256(pdf).hexdigest(),
            },
            'evidencias':[{
                'id_evidencia':'ART-001-E1','descricao':'Synthetic fixture only.',
                'limitacoes':'No scientific content.','status_validacao':'pendente',
                'rastreabilidade':{
                    'paginas_pdf':[1],'trecho_fonte':self.quote,
                    'sha256_trecho':hashlib.sha256(self.quote.encode('utf-8')).hexdigest(),
                    'conferencia_textual_nao_equivale_aprovacao':True,
                },
            }],
        }
        folder = self.root/'base'/'ART-001_TEST'
        folder.mkdir(parents=True)
        self.path = folder/'evidencias.json'

    def audit(self, *, source=True):
        self.path.write_text(json.dumps(self.article),encoding='utf-8')
        return audit_scientific_base(self.root/'base',self.archive if source else None)

    def test_verified_quote_does_not_approve_or_modify_evidence(self):
        self.path.write_text(json.dumps(self.article),encoding='utf-8')
        before = self.path.read_bytes()
        report = audit_scientific_base(self.root/'base',self.archive)
        self.assertEqual(report['errors'],[])
        self.assertEqual(report['articles'][0]['trechos_conferidos'],1)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual(json.loads(self.path.read_text())['evidencias'][0]['status_validacao'],'pendente')

    def test_invented_passage_fails_even_with_a_matching_quote_hash(self):
        trace = self.article['evidencias'][0]['rastreabilidade']
        trace['trecho_fonte'] = 'An invented claim that never appears in the original PDF.'
        trace['sha256_trecho'] = hashlib.sha256(trace['trecho_fonte'].encode()).hexdigest()
        self.assertTrue(any('não encontrado' in e for e in self.audit()['errors']))

    def test_pdf_content_change_is_detected(self):
        with ZipFile(self.archive,'w') as bundle:
            bundle.writestr('ARTIGOS/001.pdf',text_pdf(['Different synthetic content, not the original passage.']))
        errors = self.audit()['errors']
        self.assertTrue(any('ZIP diverge' in e for e in errors))
        self.assertTrue(any('PDF diverge' in e for e in errors))

    def test_missing_pdf_is_reported(self):
        self.article['fonte_documental']['entrada_zip'] = 'ARTIGOS/missing.pdf'
        self.assertTrue(any('ausente no ZIP' in e for e in self.audit()['errors']))

    def test_wrong_or_boolean_page_is_rejected(self):
        for page in [0,2,True]:
            with self.subTest(page=page):
                self.article['evidencias'][0]['rastreabilidade']['paginas_pdf'] = [page]
                self.assertTrue(any('páginas PDF inválidas' in e for e in self.audit()['errors']))

    def test_duplicate_identifiers_are_rejected(self):
        self.article['evidencias'].append(copy.deepcopy(self.article['evidencias'][0]))
        self.assertTrue(any('duplicado' in e for e in self.audit(source=False)['errors']))

    def test_absent_metadata_is_not_treated_as_verified(self):
        self.article['evidencias'][0].pop('rastreabilidade')
        self.assertTrue(any('falta rastreabilidade' in e for e in self.audit(source=False)['errors']))

    def test_metadata_only_audit_does_not_claim_source_verification(self):
        report = self.audit(source=False)
        self.assertEqual(report['errors'],[])
        self.assertFalse(report['source_checked'])
        self.assertEqual(report['articles'][0]['trechos_conferidos'],0)

    def test_pdf_normalization_preserves_words_and_expands_ligatures(self):
        self.assertEqual(normalize_source('ef\ufb01cacy of learn-\ning\n strategies'),'efficacy of learning strategies')

    def test_repository_batch_preserves_legacy_ids_and_requires_review_of_additions(self):
        from apps.assistant.scientific_base import SCIENTIFIC_BASE
        old_counts = [3,2,3,4,3,2,2,4,2,4,2,3,2,3]
        evidence = SCIENTIFIC_BASE['evidence']
        for number,count in enumerate(old_counts,1):
            for index in range(1,count+1):
                self.assertIn(f'ART-{number:03}-E{index}',evidence)
        additions = [e for e in evidence.values() if e.get('lote_extracao')=='artigos-2026-11-29']
        self.assertTrue(additions)
        self.assertEqual({e['article_id'] for e in additions},{f'ART-{n:03}' for n in range(1,15)})
        self.assertTrue(all(e['status_validacao']=='pendente' for e in additions))
        self.assertEqual(audit_scientific_base()['errors'],[])


if __name__ == '__main__':
    unittest.main()
