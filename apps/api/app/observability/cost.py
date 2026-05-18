class CostTracker:
    def __init__(self):
        self.total = 0.0

    def add(self, amount: float):
        self.total += amount
