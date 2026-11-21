"""Navigation recovery must never accept stale or incomplete application state."""
import unittest
from scripts.browser_navigation import navigate


class NavigationTests(unittest.TestCase):
    def test_timeout_still_requires_new_document_application_and_styles(self):
        calls=[]
        def run(*args):
            calls.append(args)
            if args[0]=='open':raise RuntimeError('Operation timed out')
        result=navigate(run,'http://127.0.0.1:1234')
        self.assertTrue(result['navigation_timeout_recovered'])
        target=calls[0][1];condition=calls[1][2]
        self.assertIn(target,condition)
        self.assertIn('pmAccount',condition)
        self.assertIn('e.sheet',condition)
        self.assertEqual(len(calls),2)

    def test_readiness_failure_and_non_timeout_error_still_fail(self):
        for first_error in (None,RuntimeError('Operation timed out'),RuntimeError('Failed to read (os error 10060)')):
            def run(*args):
                if args[0]=='open' and first_error:raise first_error
                if args[0]=='wait':raise RuntimeError('Fresh page did not become ready')
            with self.assertRaisesRegex(RuntimeError,'Fresh page'):navigate(run,'http://127.0.0.1:1234')
        def failed(*args):raise RuntimeError('Browser connection closed')
        with self.assertRaisesRegex(RuntimeError,'connection closed'):navigate(failed,'http://127.0.0.1:1234')
