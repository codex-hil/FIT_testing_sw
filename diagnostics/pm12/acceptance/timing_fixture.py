"""Temporary LHC/SFP0/DIO setup for Ethernet timing tests, with exact rollback.

The clock controller is closed during measurements so existing DIO/phase tools
can exclusively use the shared FTDI I2C interface. No divider/NVM writes.
"""
from contextlib import contextmanager
from pathlib import Path

@contextmanager
def controller():
    import usb.core
    from pyftdi.i2c import I2cController
    from host.hardware_test import identify
    path=Path(identify()['sysfs'])
    if path.name!='1-6.2':raise ValueError('Wrong Kasli USB fixture')
    dev=usb.core.find(idVendor=0x403,idProduct=0x6011,bus=int((path/'busnum').read_text()),address=int((path/'devnum').read_text()))
    ctl=I2cController();gpio=None
    try:
        ctl.configure(dev,interface=2,frequency=50000,direction=0x60,initial=0x40)
        gpio=ctl.get_gpio();gpio.set_direction(0x60,0x60);gpio.write(0x40)
        yield ctl
    finally:
        if gpio is not None:gpio.write(0)
        ctl.terminate()

def rd(ctl,address,reg):return ctl.exchange(address,bytes([reg]),1)[0]
def wr(ctl,address,reg,value):ctl.write(address,bytes([reg,value]))

@contextmanager
def retained_lhc(report):
    from host.lhc_reference import lhc_bypass
    with lhc_bypass(report,enable_sfp2=True) as ctl:
        old=report['gpio_before']
        if rd(ctl,0x74,0)&16:raise ValueError('SFP0 module absent')
        try:
            wr(ctl,0x74,2,old[2]&~2);wr(ctl,0x74,6,old[6]&~2)
            report['sfp0_enabled']={r:rd(ctl,0x74,r) for r in (0,2,6)}
            if report['sfp0_enabled'][0]&2:raise ValueError('SFP0 TX still disabled')
        except BaseException:
            wr(ctl,0x74,2,old[2]);wr(ctl,0x74,6,old[6]);raise
        report['keep_configuration']=True
    # Existing helper now closed FTDI while retaining its verified bypass.
    try:yield
    finally:
        with controller() as ctl:
            ctl.write(0x70,b'\x08')
            if [rd(ctl,0x68,r) for r in (134,135)]!=[1,0x82]:raise ValueError('Wrong Si5324; restore inhibited')
            sfp=report['sfp2_before'];si=report['si_before'];gpio=report['gpio_before']
            for r in (2,6):wr(ctl,0x75,r,sfp[r])
            report['sfp2_restored']={r:rd(ctl,0x75,r) for r in (2,6)}
            if any(report['sfp2_restored'][r]!=sfp[r] for r in (2,6)):raise ValueError('SFP2 restore failed')
            wr(ctl,0x68,3,rd(ctl,0x68,3)|0x20)
            for r in (21,4,11,6,10,0,3):wr(ctl,0x68,r,si[r])
            report['si_restored']={r:rd(ctl,0x68,r) for r in si}
            if report['si_restored']!=si:raise ValueError('Si5324 restore failed')
            for r in (2,3,6,7):wr(ctl,0x74,r,gpio[r])
            report['gpio_restored']={r:rd(ctl,0x74,r) for r in (2,3,6,7)}
            if any(report['gpio_restored'][r]!=gpio[r] for r in (2,3,6,7)):raise ValueError('SFP0/1/clock-select restore failed')
            ctl.write(0x70,bytes([report['mux_before']]))
            report['keep_configuration']=False;report['configuration_restored']=True

@contextmanager
def slot_service(ctl,slot):
    if slot not in (6,7):raise ValueError('Only confirmed timing slots6/7 are serviced')
    old_mux=ctl.read(0x70,1)[0];saved=None
    try:
        ctl.write(0x70,b'\x08');saved=[rd(ctl,0x76,r) for r in range(8)];base=(saved[3]&0x1f)|0x20
        wr(ctl,0x76,3,base|0x80);wr(ctl,0x76,7,saved[7]&0x1f)
        wr(ctl,0x76,2,1<<[0,2,3,1,4,7,6,5][slot-1]);wr(ctl,0x76,6,0);wr(ctl,0x76,3,base|0x40)
        ctl.write(0x70,b'\x48');yield
    finally:
        if saved is not None:
            ctl.write(0x70,b'\x08');wr(ctl,0x76,3,base|0x80);wr(ctl,0x76,6,255)
            for reg in (2,7,6,3):wr(ctl,0x76,reg,saved[reg])
        ctl.write(0x70,bytes([old_mux]))

def slot_mask(slot,value=None):
    with controller() as ctl,slot_service(ctl,slot):
        before=ctl.read(0x3e,1)[0]|(ctl.read(0x3f,1)[0]<<8)
        if value is not None:
            if not 0<=value<65536:raise ValueError('Invalid DIO direction mask')
            ctl.write(0x3e,bytes([value&255]));ctl.write(0x3f,bytes([value>>8]))
        after=ctl.read(0x3e,1)[0]|(ctl.read(0x3f,1)[0]<<8)
        if value is not None and after!=value:raise ValueError('DIO direction readback differs')
        return dict(slot=slot,before=before,after=after)

def bind_endpoint(d,physical,state,save):
    """Two-way physical/network challenge; restore the finite RAW read cursor."""
    import secrets
    old=physical.read(0x20);binding=dict(original_cursor=old,checks=[])
    state['endpoint_binding']=binding;save()
    try:
        if d.read(0x20)!=old:raise ValueError('Kasli physical/network cursor mismatch')
        first=(old+1+secrets.randbelow(2047))%4096
        second=(first+1+secrets.randbelow(2047))%4096
        physical.identity_cursor(first)
        binding['checks'].append(dict(direction='UART-to-IPbus',written=first,readback=d.read(0x20)));save()
        if binding['checks'][-1]['readback']!=first:raise ValueError('Kasli network endpoint not bound to physical UART')
        # GatePhaseIPbusDevice.write(0x20) changes its local bulk-buffer
        # cursor only. Identity binding must address the physical CSR.
        d.client.write(0x20//4,[second])
        binding['checks'].append(dict(direction='IPbus-to-UART',written=second,readback=physical.read(0x20)));save()
        if binding['checks'][-1]['readback']!=second:raise ValueError('Kasli reverse endpoint binding failed')
        binding['status']='PASS'
    finally:
        physical.identity_cursor(old)
        binding['physical_cursor_restored']=physical.read(0x20)==old
        if not binding['physical_cursor_restored']:raise ValueError('Kasli identity cursor restoration failed')
        save()

def prepare_io(state,save,physical):
    import client
    from host.gate_phase_ipbus import GatePhaseIPbusDevice
    from fixture_batch import load_timing
    m=load_timing();d=GatePhaseIPbusDevice(client=client.Client('192.168.2.241'))
    try:
        bind_endpoint(d,physical,state,save)
        before={hex(r):d.read(r) for r in (0x144,0x150,0x154,0xe0)}
        if before['0xe0']!=0:raise ValueError('Pre-existing CFD transmitter active')
        state.update(before_registers=before,slot6=slot_mask(6),slot7=slot_mask(7),armed=True);save()
        adapter=m.HeldAdapter(d)
        from hold_spi import hold_directions
        with hold_directions(adapter,adapter.mask) as held:
            state['slot6']=held;save()
            d.write(0x154,600)
            signatures=[adapter.transfer(True,address) for address in (0,1,2)]
            if signatures!=[0x4844,0x4d49,1]:raise ValueError('HDMI diagnostic signatures failed')
        # Firmware transmitter is quiescent before servicing slot7 directions.
        m.Slot7Inputs(d).stop();state['slot7']=slot_mask(7,0)
        state.update(signatures=signatures,held_hdmi=dict(enable=d.read(0x144),state=d.read(0x150),divider=d.read(0x154)));save()
        return state
    finally:d.close()

def check_endpoint(state,save,physical):
    """Identify SFP0 independently before PM12 discovery; no DIO/output writes."""
    import client
    from host.gate_phase_ipbus import GatePhaseIPbusDevice
    state['physical_registers']={hex(reg):physical.read(reg) for reg in (0,4,0xd0,0xd4,0x144,0x150)};save()
    import time
    state['discovery']=[]
    for index in range(10):
        probe=client.Client('192.168.2.241');probe.s.settimeout(.25)
        try:row=dict(index=index,reply=probe.transact(0,0xd0//4,count=1))
        except Exception as error:row=dict(index=index,error=repr(error))
        finally:probe.close()
        state['discovery'].append(row);save()
        if len(state['discovery'])>=2 and all(item.get('reply')==[0x49504232] for item in state['discovery'][-2:]):break
        time.sleep(.5)
    else:raise ValueError('SFP0 explicit discovery failed; no network measurement or stimulus')
    d=GatePhaseIPbusDevice(client=client.Client('192.168.2.241'))
    try:
        bind_endpoint(d,physical,state,save)
        state['observed_registers']={hex(reg):d.read(reg) for reg in (0,4,0xd0,0xd4,0x144,0x150)};save()
    finally:d.close()

def restore_io(state,bridge):
    # Called only after the original Kasli image was loaded. Never reverse
    # external direction latches into active FPGA transmitters.
    if bridge.read(0x144)!=0 or bridge.read(0xe0)!=0:raise ValueError('FPGA transmitters not released; DIO restore inhibited')
    slot6=slot_mask(6,state['slot6']['before']);slot7=slot_mask(7,state['slot7']['before'])
    return dict(slot6=slot6,slot7=slot7,status='PASS',scope='Explicit bounded post-measurement restoration after original SRAM load; HDMI held throughout measurements')
