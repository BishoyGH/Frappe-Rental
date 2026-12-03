from frappe.tests.utils import FrappeTestCase

from frappe_rental.pwa import ServiceWorkerRenderer


class TestPWA(FrappeTestCase):
	def test_service_worker_renderer(self):
		self.assertTrue(ServiceWorkerRenderer("rental/sw.js", 200).can_render())
		self.assertFalse(ServiceWorkerRenderer("rental/other", 200).can_render())
		response = ServiceWorkerRenderer("rental/sw.js", 200).render()
		self.assertEqual(response.headers["Service-Worker-Allowed"], "/rental/")
		self.assertIn("javascript", response.mimetype)
		self.assertIn(b"fetch", response.get_data())
