"""Finite Kasli clock ratio check relative to nominal125MHz Ethernet PLL.

Uses the same counter ratio as the qualified LPM fixture diagnostic. This is
not an absolute calibrated frequency measurement or a jitter qualification.
"""
import time

REGISTERS={'sys_cycles':0x10c,'fixed_half':0x1a0,'status1':0x104,'lan_link':0x124}

def analyze(samples,reference_mhz,multiplier=3):
    ds=(samples[-1]['sys_cycles']-samples[0]['sys_cycles'])&0xffffffff
    df=(samples[-1]['fixed_half']-samples[0]['fixed_half'])&0xffffffff
    elapsed=samples[-1]['monotonic_s']-samples[0]['monotonic_s']
    if not 1.5<=elapsed<15 or not df:raise ValueError('Clock counter observation interval invalid')
    hz=62500000*ds/df;expected=reference_mhz*1e6*multiplier
    relative=hz/expected-1
    return dict(status='PASS' if abs(relative)<.0005 else 'FAIL',sys_hz_relative_to_nominal_eth_pll=hz,
                configured_lhc_reference_mhz=reference_mhz,reference_multiplier=multiplier,
                expected_sys_hz=expected,relative_frequency_error=relative,tolerance_fraction=.0005,
                samples=samples,scope='Finite counter ratio relative to nominal125MHz Ethernet PLL; not calibrated frequency/jitter')

def measure(device,reference_mhz,multiplier=3):
    def sample():return dict(monotonic_s=time.monotonic(),**{name:device.read(address) for name,address in REGISTERS.items()})
    before=sample();time.sleep(2);return analyze([before,sample()],reference_mhz,multiplier)

PRIVATE={'signature':0x1a4,'sequence':0x1a8,'flags':0x1ac,'tx_half':0x1b0,
         'rx_half':0x1b4,'fixed_half':0x1b8,'window_sys_cycles':0x1bc,'valid_ci':0x1c0,'invalid_symbols':0x1c4}

def analyze_private(samples,reference_mhz):
    valid=[row for row in samples if row['sequence_before']==row['sequence']==row['sequence_after']
           and row['signature']==0x434c4b32 and row['sequence'] and row['flags']&3==3
           and row['window_sys_cycles']==60000000 and row['fixed_half']]
    expected=reference_mhz*1e6*1.5
    result=dict(status='NOT_READY',samples=samples,expected_word_clock_hz=expected,
                scope='Coherent gateware clock window, relative to nominal62.5MHz Ethernet half-clock; not calibrated frequency/jitter')
    if valid:
        last=valid[-1];rates={name:62500000*last[name+'_half']/last['fixed_half'] for name in ('tx','rx')}
        result.update(status='PASS' if all(abs(hz/expected-1)<.0005 for hz in rates.values()) else 'FAIL',
                      word_clock_hz=rates,selected_sequence=last['sequence'],
                      pcs_window='PASS' if last['invalid_symbols']==0 and last['valid_ci']>1000 else 'ERROR_OBSERVED',
                      invalid_symbols=last['invalid_symbols'],valid_ci=last['valid_ci'])
    return result

def measure_private(device,reference_mhz):
    samples=[]
    for index in range(3):
        first=device.read(0x1a8);row={name:device.read(address) for name,address in PRIVATE.items()}
        row.update(sequence_before=first,sequence_after=device.read(0x1a8));samples.append(row)
        if index<2:time.sleep(.55)
    return analyze_private(samples,reference_mhz)
