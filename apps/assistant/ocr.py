"""Local rasterization and OCR. No document is sent to a network service."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def recognize_pages(path, pages, *, max_pages=100, timeout=90):
    if not pages:
        return {}, 'not_needed'
    import pypdfium2 as pdfium
    from PIL import ImageStat
    recognized = {}
    with tempfile.TemporaryDirectory(prefix='eleva-ocr-') as folder:
        manifest=[]
        pdf=pdfium.PdfDocument(str(path))
        try:
            for number in pages[:max_pages]:
                page=pdf[number-1]
                scale=min(2.5,2400/max(page.get_size()))
                bitmap=page.render(scale=scale)
                image=bitmap.to_pil().convert('RGB')
                # Do not send an entirely blank page to OCR.
                if max(ImageStat.Stat(image.resize((120,120))).stddev)<1:
                    image.close(); bitmap.close(); page.close(); continue
                target=Path(folder)/f'page-{number}.png'
                image.save(target); image.close(); bitmap.close(); page.close()
                manifest.append({'page':number,'path':str(target)})
        finally:
            pdf.close()
        if not manifest:
            return {}, 'blank_pages'
        if os.name=='nt':
            input_path=Path(folder)/'manifest.json'
            input_path.write_text(json.dumps(manifest),encoding='utf-8')
            result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(Path(__file__).with_name('ocr_windows.ps1')),'-Manifest',str(input_path)],capture_output=True,timeout=timeout)
            if result.returncode:
                return {}, 'windows_ocr_unavailable'
            parsed=json.loads(result.stdout.decode('utf-8-sig'))
            if isinstance(parsed,dict): parsed=[parsed]
            recognized={int(item['page']):item['text'] for item in parsed if isinstance(item.get('text'),str)}
            return recognized,'windows_ocr'
        executable=shutil.which('tesseract')
        if not executable:
            return {}, 'tesseract_unavailable'
        for item in manifest:
            result=subprocess.run([executable,item['path'],'stdout','-l','por+eng'],capture_output=True,timeout=timeout)
            if result.returncode==0:
                recognized[item['page']]=result.stdout.decode('utf-8',errors='replace')
        return recognized,'tesseract'
