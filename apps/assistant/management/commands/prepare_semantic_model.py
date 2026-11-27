import json

from django.core.management.base import BaseCommand

from apps.assistant import semantic


class Command(BaseCommand):
    help='Baixa uma vez pesos públicos de embeddings locais. Não envia documentos e não usa créditos OpenAI.'

    def handle(self,*args,**options):
        from huggingface_hub import HfApi,snapshot_download
        path=semantic.model_path(); path.mkdir(parents=True,exist_ok=True)
        revision=HfApi(token=False).model_info(semantic.REPOSITORY).sha
        snapshot_download(semantic.REPOSITORY,revision=revision,local_dir=path,allow_patterns=['*.json','model_optimized.onnx'],token=False)
        (path/'eleva-model.json').write_text(json.dumps({'repository':semantic.REPOSITORY,'revision':revision}),encoding='utf-8')
        encoded=semantic.vectors(['Consulta de teste local sobre aprendizagem.'])
        self.stdout.write(f'Modelo local pronto: {semantic.version()}; dimensões: {len(encoded[0])}. Sem chamada OpenAI.')
