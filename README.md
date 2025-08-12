# Dashboard de Campanha Digital (Streamlit)

Pronto para publicar no **Render.com** ou **Streamlit Community Cloud**.

## 🚀 Rodar localmente
```bash
pip install -r requirements.txt
streamlit run app.py
```

## ☁️ Deploy no Render.com
1. Suba este projeto no GitHub.
2. Em https://dashboard.render.com → **New → Web Service** → conecte o repo.
3. Configure:
   - Runtime: **Python 3.11** (ou deixe o `runtime.txt` cuidar disso)
   - Build Command:
     ```
     pip install --upgrade pip setuptools wheel
     pip install -r requirements.txt
     ```
   - Start Command:
     ```
     streamlit run app.py --server.port=$PORT --server.address=0.0.0.0
     ```
4. Crie o serviço e aguarde o build.

## 📦 Estrutura
```
streamlit_campaign_dashboard/
├── app.py
├── requirements.txt
├── runtime.txt
├── README.md
└── data/
    └── synthetic_campaign.csv
```

## 📝 Observações
- Se aparecer erro de `metadata-generation-failed`, revise a versão de Python (3.11) e o `requirements.txt` deste projeto.
- Você pode enviar seu próprio CSV no app; colunas esperadas: `date, city, platform, objective, budget, impressions, reach, clicks, leads, conversions`. O app calcula `ctr`, `cpc` e `cpl` se não existirem.
