import { mkdir, copyFile } from 'node:fs/promises';
await mkdir('static/vendor', { recursive: true });
for (const [source, target] of [
  ['node_modules/alpinejs/dist/cdn.min.js', 'static/vendor/alpine.min.js'],
  ['node_modules/fullcalendar/index.global.min.js', 'static/vendor/fullcalendar.min.js'],
  ['node_modules/@fullcalendar/core/locales/pt-br.global.min.js', 'static/vendor/fullcalendar-pt-br.min.js'],
]) await copyFile(source, target);
console.log('Alpine.js e FullCalendar copiados para os estáticos locais.');
await mkdir('static/fonts', { recursive: true });
for (const font of ['inter', 'sora']) {
  for (const subset of ['latin', 'latin-ext']) {
    const file = `${font}-${subset}-wght-normal.woff2`;
    await copyFile(`node_modules/@fontsource-variable/${font}/files/${file}`, `static/fonts/${file}`);
  }
  await copyFile(`node_modules/@fontsource-variable/${font}/LICENSE`, `static/fonts/${font}-OFL.txt`);
}
console.log('Inter e Sora originais e licenças OFL copiadas para os estáticos locais.');
