# ml/train_lstm.py
import torch
import torch.nn as nn
import numpy as np

class DemandLSTM(nn.Module):
    def __init__(self, input_size, hidden_size=64, num_layers=2, dropout=0.2):
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers,
                            batch_first=True, dropout=dropout)
        self.fc = nn.Linear(hidden_size, 1)
        self.relu = nn.ReLU()

    def forward(self, x):
        out, _ = self.lstm(x)
        return self.relu(self.fc(out[:, -1, :]))  # last timestep

def create_sequences(data, seq_len=14):
    X, y = [], []
    for i in range(len(data) - seq_len):
        X.append(data[i:i+seq_len])
        y.append(data[i+seq_len])
    return np.array(X), np.array(y)

def train_lstm(series: np.ndarray, product_id: int):
    from sklearn.preprocessing import MinMaxScaler
    
    scaler = MinMaxScaler()
    scaled = scaler.fit_transform(series.reshape(-1, 1)).flatten()
    
    X, y = create_sequences(scaled, seq_len=14)
    X_t = torch.FloatTensor(X).unsqueeze(-1)
    y_t = torch.FloatTensor(y)
    
    model = DemandLSTM(input_size=1)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    criterion = nn.MSELoss()
    
    for epoch in range(100):
        model.train()
        optimizer.zero_grad()
        pred = model(X_t).squeeze()
        loss = criterion(pred, y_t)
        loss.backward()
        optimizer.step()
        if epoch % 20 == 0:
            print(f"Epoch {epoch}: loss={loss.item():.4f}")
    
    torch.save({'model': model.state_dict(), 'scaler': scaler},
               f"models/lstm_product_{product_id}.pt")
    return model, scaler