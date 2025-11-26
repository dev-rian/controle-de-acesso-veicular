from collections import Counter

class SistemaVotacao:
    def __init__(self, buffer_size=3, quorum=2):
        self.buffer = []
        self.limit = buffer_size
        self.quorum = quorum

    def processar(self, placa):
        if not placa: return None
        
        self.buffer.append(placa)
        
        # Mantém o buffer do tamanho limite
        if len(self.buffer) > self.limit:
            self.buffer.pop(0)
            
        # Conta os votos
        contagem = Counter(self.buffer)
        if not contagem: return None
        
        vencedor, votos = contagem.most_common(1)[0]
        
        # Se atingiu o quorum
        if votos >= self.quorum:
            return vencedor
            
        return None

    def reset(self):
        """Limpa a memória imediatamente. Usado após o envio."""
        self.buffer = []