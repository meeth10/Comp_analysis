import {mkdirSync, copyFileSync} from 'node:fs';
mkdirSync('dist/src', {recursive:true});
copyFileSync('index.html','dist/index.html');
copyFileSync('src/app.js','dist/src/app.js');
copyFileSync('src/style.css','dist/src/style.css');
console.log('Built frontend/dist');
