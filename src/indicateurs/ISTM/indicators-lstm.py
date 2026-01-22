import yfinance as yf
import numpy as np
import matplotlib.pyplot as plt
from sklearn.preprocessing import MinMaxScaler
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense, LSTM

# Télécharger les données historiques
symbol = input("Entrez le symbole de l'action (ex: AAPL, TSLA): ").upper()
data = yf.download(symbol, start="2015-01-01", end="2023-11-01")

# Préparer les données pour LSTM
data = data[['Close']]
scaler = MinMaxScaler(feature_range=(0, 1))
scaled_data = scaler.fit_transform(data)

# Créer des séquences pour LSTM
sequence_length = 50
X, y = [], []
for i in range(sequence_length, len(scaled_data)):
    X.append(scaled_data[i-sequence_length:i, 0])
    y.append(scaled_data[i, 0])

X, y = np.array(X), np.array(y)
X = np.reshape(X, (X.shape[0], X.shape[1], 1))

# Diviser les données en ensembles d'entraînement et de test
train_size = int(len(X) * 0.8)
X_train, X_test = X[:train_size], X[train_size:]
y_train, y_test = y[:train_size], y[train_size:]

# Construire le modèle LSTM
model = Sequential()
model.add(LSTM(units=50, return_sequences=True, input_shape=(X_train.shape[1], 1)))
model.add(LSTM(units=50))
model.add(Dense(1))

# Compiler le modèle
model.compile(optimizer='adam', loss='mean_squared_error')

# Entraîner le modèle
model.fit(X_train, y_train, epochs=20, batch_size=32)

# Prédictions
y_pred = model.predict(X_test)
y_pred = scaler.inverse_transform(y_pred.reshape(-1, 1))
y_test = scaler.inverse_transform(y_test.reshape(-1, 1))

# Visualisation des résultats
plt.figure(figsize=(14, 6))
plt.plot(data.index[-len(y_test):], y_test, label="Prix réel", color="blue")
plt.plot(data.index[-len(y_test):], y_pred, label="Prédictions", color="orange")
plt.title(f"Prédictions du prix de clôture ({symbol}) - LSTM")
plt.xlabel("Date")
plt.ylabel("Prix ($)")
plt.legend()
plt.grid()
plt.show()
