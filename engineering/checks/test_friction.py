import json
import subprocess
import unittest


class ReminderTests(unittest.TestCase):
    def test_observation_is_optional_and_interruption_is_nonblocking(self):
        for event, expected in [({}, False), ({"hook_event_name": "Stop"}, True),
                                ({"hook_event_name": "Interrupt"}, True),
                                ({"hook_event_name": "Stop", "stop_hook_active": True}, False)]:
            reply = subprocess.check_output(["node", ".agents/hooks/friction-reminder.mjs"],
                                            input=json.dumps(event), text=True)
            self.assertEqual(set(json.loads(reply)), {"systemMessage"} if expected else set())
