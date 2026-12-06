import unittest
from multi_agent.supervisor import app


class TestMultiAgentSupervisor(unittest.TestCase):

    def run_agent(self, question):
        return app.invoke({
            "question": question,
            "worker": "",
            "result": ""
        })

    def test_research_question(self):
        result = self.run_agent("Research the benefits of AI")
        self.assertEqual(result["worker"], "Researcher")

    def test_math_question(self):
        result = self.run_agent("Calculate 25 multiplied by 4")
        self.assertEqual(result["worker"], "Math")

    def test_math_calculation(self):
        result = self.run_agent("Calculate 25 multiplied by 4")
        self.assertIn("100.0", result["result"])


if __name__ == "__main__":
    unittest.main()
