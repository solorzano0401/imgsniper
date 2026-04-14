# 🎯 IMG Sniper — Descargador de Imágenes Web

Detecta, previsualiza y descarga imágenes de cualquier página web. Interfaz web moderna con descarga en ZIP.

---

## 🚀 Deploy Gratis en Render.com (Recomendado)

### Paso 1 — Subir a GitHub
1. Crea una cuenta en [github.com](https://github.com) si no tienes
2. Crea un repositorio nuevo (puede ser privado)
3. Sube todos estos archivos:
   ```
   app.py
   requirements.txt
   Procfile
   render.yaml
   templates/
     index.html
   ```
   Puedes usar la interfaz web de GitHub → botón **"Add file"** → **"Upload files"**

### Paso 2 — Deploy en Render
1. Ve a [render.com](https://render.com) → crea cuenta gratis (con tu GitHub)
2. Clic en **"New +"** → **"Web Service"**
3. Conecta tu repositorio de GitHub
4. Render detecta el `render.yaml` automáticamente
5. Clic en **"Create Web Service"**
6. Espera ~2 minutos y obtienes tu URL pública: `https://imgsniper-xxxx.onrender.com`

> ⚠️ El plan gratuito de Render "duerme" la app tras 15 min de inactividad. La primera visita puede tardar ~30s en despertar.

---

## 💻 Ejecutar localmente

```bash
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Ejecutar
python app.py

# 3. Abrir en el navegador
http://localhost:5000
```

---

## 📁 Estructura del proyecto

```
imgsniper/
├── app.py              # Backend Flask (API)
├── requirements.txt    # Dependencias Python
├── Procfile            # Comando de inicio (Render/Heroku)
├── render.yaml         # Config automática de Render
└── templates/
    └── index.html      # Frontend completo
```

---

## ✨ Funcionalidades

- 🔍 **Detección multi-fuente**: `<img>`, `<picture>`, meta OG, CSS background
- 👁 **Preview en grid**: lazy loading de thumbnails
- ✅ **Selección flexible**: todas / ninguna / invertir / por filtro
- 📦 **Descarga en ZIP**: todas las seleccionadas empaquetadas
- 🎨 **UI moderna**: tema oscuro, animaciones, responsive

---

## 🌐 Otras opciones de hosting gratuito

| Plataforma | Notas |
|---|---|
| **Render.com** | ✅ Recomendado, fácil, sin tarjeta |
| **Railway.app** | Fácil, 500 hrs/mes gratis |
| **Fly.io** | Más técnico, muy potente |
| **Heroku** | Requiere tarjeta desde 2022 |
