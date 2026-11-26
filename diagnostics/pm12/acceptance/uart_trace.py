"""Transparent raw UART byte logging around an existing serial driver."""
import json
import time

class TraceSerial:
    _fit_uart_trace=True
    def __init__(self,serial,path):
        self.serial=serial;self.stream=open(path,'x');self.closed=False
        self.event(direction='open',port=str(getattr(serial,'port','unknown')))
    def event(self,**values):
        self.stream.write(json.dumps(dict(monotonic_s=time.monotonic(),**values))+'\n');self.stream.flush()
    def write(self,data):
        self.event(direction='write',hex=data.hex())
        try:value=self.serial.write(data)
        except Exception as error:self.event(direction='write-error',error=repr(error));raise
        self.event(direction='write-result',count=value);return value
    def read(self,size=1):
        try:data=self.serial.read(size)
        except Exception as error:self.event(direction='read-error',error=repr(error));raise
        self.event(direction='read',requested=size,hex=data.hex());return data
    def close(self):
        if not self.closed:
            try:self.serial.close()
            finally:self.event(direction='close');self.stream.close();self.closed=True
    def __getattr__(self,name):return getattr(self.serial,name)
