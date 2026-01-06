
#include "MyClass.h"

MyClass::MyClass(int v, double d) : value(v), data(d) { }

int MyClass::getValue() const {
    return value; // READ 'value'
}

void MyClass::setValue(int v) {
    value = v; // WRITE 'value'
}

void MyClass::processData() {
    data *= 2.0; // WRITE 'data'
    if (value > 0) { // READ 'value'
        data += 1.0; // WRITE 'data'
    }
}

int MyClass::calculate(int input) {
    int temp = value * 2; // READ 'value'
    double temp2 = data + input; // READ 'data'
    return static_cast<int>(temp2) + temp;
}

void ConcreteProcessor::process() {
    status++; // WRITE 'status'
}

int ConcreteProcessor::getResult() const {
    return status; // READ 'status'
}
