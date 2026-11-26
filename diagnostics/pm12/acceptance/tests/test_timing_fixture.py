import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
import types

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import timing_fixture as t


class TimingFixture(unittest.TestCase):
    def endpoint(self, shared=True):
        cursor=[4094]; remote=cursor if shared else [4094]
        physical=SimpleNamespace(read=lambda address:cursor[0],
            identity_cursor=lambda value:cursor.__setitem__(0,value))
        client=Mock()
        client.write.side_effect=lambda address,values:remote.__setitem__(0,values[0])
        network=SimpleNamespace(read=lambda address:remote[0],client=client,
            write=Mock(side_effect=AssertionError('Local bulk cursor must not be used')))
        return cursor,physical,network

    def test_binding_exercises_both_transports_and_restores_cursor(self):
        cursor,physical,network=self.endpoint();state={}
        with patch('secrets.randbelow',return_value=1):
            t.bind_endpoint(network,physical,state,lambda:None)
        self.assertEqual(cursor,[4094])
        self.assertEqual(state['endpoint_binding']['status'],'PASS')
        self.assertTrue(state['endpoint_binding']['physical_cursor_restored'])
        network.client.write.assert_called_once_with(8,[2])
        network.write.assert_not_called()

    def test_identical_initial_value_does_not_bind_another_endpoint(self):
        cursor,physical,network=self.endpoint(False);state={}
        with self.assertRaisesRegex(ValueError,'not bound'):
            t.bind_endpoint(network,physical,state,lambda:None)
        self.assertEqual(cursor,[4094]);network.client.write.assert_not_called()
        self.assertNotIn('status',state['endpoint_binding'])

    def test_direction_restore_requires_released_fpga_outputs(self):
        with patch.object(t,'slot_mask') as slot:
            with self.assertRaisesRegex(ValueError,'not released'):
                t.restore_io({},SimpleNamespace(read=lambda address:1))
            slot.assert_not_called()

    def test_restore_uses_saved_physical_masks(self):
        with patch.object(t,'slot_mask',side_effect=lambda slot,value:dict(slot=slot,after=value)) as mask:
            value=t.restore_io(dict(slot6=dict(before=0),slot7=dict(before=16)),
                SimpleNamespace(read=lambda address:0))
            self.assertEqual(value['status'],'PASS')
            self.assertEqual(mask.call_args_list[0].args,(6,0))
            self.assertEqual(mask.call_args_list[1].args,(7,16))

    def test_failed_sfp0_discovery_never_constructs_register_device(self):
        probe=Mock();probe.transact.side_effect=TimeoutError('no response')
        client=types.ModuleType('client');client.Client=Mock(return_value=probe)
        host=types.ModuleType('host');host.__path__=[]
        module=types.ModuleType('host.gate_phase_ipbus');module.GatePhaseIPbusDevice=Mock()
        state={}
        with patch.dict(sys.modules,{'client':client,'host':host,'host.gate_phase_ipbus':module}),patch('time.sleep'):
            with self.assertRaisesRegex(ValueError,'SFP0 explicit discovery'):
                t.check_endpoint(state,lambda:None,SimpleNamespace(read=lambda address:0))
        self.assertEqual(len(state['discovery']),10)
        module.GatePhaseIPbusDevice.assert_not_called()

if __name__=='__main__':unittest.main()
