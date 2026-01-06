
#ifndef MYCLASS_H
#define MYCLASS_H

class MyClass {
    int value; // Member variable 1
    double data; // Member variable 2
public:
    MyClass(int v, double d);
    int getValue() const;
    void setValue(int v);
    void processData();
    int calculate(int input);
};

class IProcessor {
public:
    virtual ~IProcessor() = default;
    virtual void process() = 0;
    virtual int getResult() const = 0;
};

class ConcreteProcessor : public IProcessor {
    int status;
public:
    void process() override;
    int getResult() const override;
};

#endif // MYCLASS_H
