# SpartaInvest

SpartaInvest est un projet qui automatise l'achat et la vente d'actions en utilisant des indicateurs financiers pour prendre des décisions basées sur des calculs d'indicateurs techniques.

## Objectifs du projet
Calculer divers indicateurs financiers (par exemple, RSI, MACD, moyennes mobiles).
Dockeriser le tout. 

## Prérequis

- **Environnement Python** :
  - Python 3.9 ou version ultérieure.
  - Bibliothèques nécessaires :
    ```pip install -r requirements.txt```

- **Docker** :
- **Postgres** :

- **Config file** :
```
DATABASE_URL = "postgresql+psycopg2://USERNAME:PASSWORD@HOST:PORT/DB"
SCHEMA_NAME = "data_admin"
TABLE_NAME = "TSAI_CRD_INDICATEUR"
```

## Utilisation
````all_rule.py```` : Calcul des indicateurs financiers   
````main.py````: file to launch with docker