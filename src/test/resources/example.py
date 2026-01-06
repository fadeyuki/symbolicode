# example.py
class Animal:
    def __init__(self, name):
        self.name = name

    def speak(self):
        pass

class Dog(Animal):
    def speak(self):
        return f"{self.name} says woof!"

    def fetch(self, item):
        return f"{self.name} fetched {item}"

class Cat(Animal):
    def speak(self):
        return f"{self.name} says meow!"