# Рендер Canvas в PNG

В виртуальном окружении выполни `python3 -m pip install playwright Pillow` и
`python3 -m playwright install chromium`. Сохрани пример как render.py в рабочем каталоге.
Запусти `python3 render.py`. Файл example.png будет перезаписан.

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1024, "height": 1024}, device_scale_factor=1)
    page.set_content('<style>body{margin:0}</style><canvas width="1024" height="1024"></canvas>')
    page.evaluate('''seed => {
      const c = document.querySelector('canvas').getContext('2d');
      const rnd = () => ((seed = (Math.imul(1664525,seed)+1013904223)>>>0) / 4294967296);
      c.fillStyle='#e9e3d6'; c.fillRect(0,0,1024,1024);
      c.fillStyle='#232a2210';
      for(let i=0;i<18000;i++) c.fillRect(rnd()*1024,rnd()*1024,2,2);
      c.translate(512,512); c.strokeStyle='#232a22'; c.lineCap='round';
      c.fillStyle='#fbd5a9'; c.beginPath(); c.arc(8,-8,295,0,2*Math.PI); c.fill();
      for(const radius of [320,268]) for(const width of [11,4]) {
        const phase=rnd()*6.28;
        c.beginPath(); c.lineWidth=width;
        for(let i=0;i<=360;i++) {
          const t=i*Math.PI/180, r=radius+5*Math.sin(5*t+phase)+3*Math.cos(9*t);
          c.lineTo(r*Math.cos(t),r*Math.sin(t));
        }
        c.closePath(); c.stroke();
      }
      c.lineWidth=13; c.beginPath();
      for(let i=0;i<10;i++) {
        const r=i%2?87:192, t=Math.PI*i/5-Math.PI/2;
        c.lineTo(r*Math.cos(t),r*Math.sin(t));
      }
      c.closePath(); c.stroke();
    }''', 42)
    page.screenshot(path="example.png")
    browser.close()
```

Для асинхронной отрисовки дождись завершения загрузки шрифтов и сигнала готовности рисунка.
Фиксируй версию браузера и масштаб. Не используй время и Math.random для генерации деталей.
