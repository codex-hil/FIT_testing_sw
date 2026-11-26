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
