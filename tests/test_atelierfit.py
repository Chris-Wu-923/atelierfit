"""Exercise the local server and Clothsy HTTP contract without external calls."""
import base64
import json
import secrets
import threading
import unittest
from http.client import HTTPConnection
from unittest.mock import Mock

from atelierfit.catalog import get_catalog, get_wardrobe_base
from atelierfit.clothsy_client import (
    ClothsyAPIError, ClothsyClient, HttpResponse, MAX_IMAGE_BYTES,
    build_tryon_payload, validate_image_bytes,
)
from atelierfit.fit_engine import analyze_fit
from atelierfit.impact_engine import calculate_return_impact, evaluate_capsule_compatibility
from server import AppState, create_server, decode_base64_image

COAT = get_catalog()[0]['id']
BODY = dict(height_cm=178, chest_cm=96, waist_cm=80, shoulder_cm=44.5)
PNG = b'\x89PNG\r\n\x1a\n'
PAIR = dict(person={'imageId': 'img_a'}, garment={'imageId': 'img_b'}, consent=True)


def reply(http_status, **fields):
    return HttpResponse(http_status, json.dumps(fields).encode(), {})


class FitTests(unittest.TestCase):
    def test_catalog_sizes_and_zones(self):
        self.assertEqual(len(get_catalog()), 4)
        for item in get_catalog():
            fit = analyze_fit(**BODY, garment_id=item['id'])
            self.assertEqual(len(fit['all_sizes']), 6)
            self.assertEqual(fit['confidence_score'], max(s['fit_score'] for s in fit['all_sizes']))
            self.assertEqual({z['zone'] for z in fit['zones']}, {'shoulder', 'waist', 'length', 'chest'})
            self.assertTrue(all(0 <= z['gauge'] <= 100 for z in fit['zones']))

    def test_coat_ease(self):
        fit = analyze_fit(**BODY, garment_id=COAT)
        self.assertEqual(fit['recommended_size'], 'M')
        for z in fit['zones'][:3]:
            self.assertAlmostEqual(z['ease_cm'], z['garment_cm'] - z['body_cm'])

    def test_out_of_range_measurement(self):
        for field in BODY:
            with self.subTest(field=field), self.assertRaises(ValueError):
                analyze_fit(**{**BODY, field: -1}, garment_id=COAT)

    def test_unknown_garment(self):
        with self.assertRaises(ValueError):
            analyze_fit(**BODY, garment_id='unknown')

    def test_unknown_cut(self):
        with self.assertRaises(ValueError):
            analyze_fit(**BODY, garment_id=COAT, silhouette_override='invalid')

    def test_visual_scenario_does_not_resize(self):
        a = analyze_fit(**BODY, garment_id=COAT)
        b = analyze_fit(**BODY, garment_id=COAT, tryon_completed=True)
        self.assertEqual(a['all_sizes'], b['all_sizes'])
        self.assertLess(b['return_risk_pct'], a['return_risk_pct'])

    def test_capsule_rank_and_cost(self):
        data = evaluate_capsule_compatibility(garment_id=COAT)
        scores = [p['score'] for p in data['pairings']]
        self.assertEqual(len(scores), len(get_wardrobe_base()))
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(data['cost_per_wear_usd'], round(data['garment_price_usd']/data['estimated_annual_wears'], 2))

    def test_capsule_empty(self):
        data = evaluate_capsule_compatibility(garment_id=COAT, selected_wardrobe_ids=[])
        self.assertEqual((data['pairings'], data['outfits_unlocked']), ([], 0))

    def test_capsule_deduplicates(self):
        piece = get_wardrobe_base()[0]['id']
        data = evaluate_capsule_compatibility(garment_id=COAT, selected_wardrobe_ids=[piece, piece])
        self.assertEqual([p['piece_id'] for p in data['pairings']], [piece])

    def test_impact_formula(self):
        data = calculate_return_impact(monthly_orders=1000, avg_order_value_usd=100,
                                       baseline_return_rate_pct=25, processing_cost_per_return_usd=10,
                                       tryon_adoption_pct=50, fit_return_reduction_pct=20)
        self.assertEqual(data['avoided_annual_returns'], 204)
        self.assertEqual(data['annual_savings_usd'], 204 * 24)
        self.assertEqual(data['avoided_co2e_kg'], 856.8)

    def test_zero_adoption_or_effect(self):
        for k in ('tryon_adoption_pct', 'fit_return_reduction_pct', 'baseline_return_rate_pct'):
            data = calculate_return_impact(monthly_orders=500, avg_order_value_usd=80, **{k: 0})
            self.assertEqual(data['annual_savings_usd'], 0)


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.send = Mock()
        self.client = ClothsyClient(secrets.token_hex(), transport=self.send, retry_delay_seconds=0)

    def test_missing_key(self):
        with self.assertRaises(ClothsyAPIError):
            ClothsyClient('')

    def test_consent_must_be_boolean_true(self):
        for invalid in (False, 1, 'true', None):
            with self.assertRaises(ClothsyAPIError):
                build_tryon_payload(**{**PAIR, 'consent': invalid})

    def test_image_source(self):
        for source in ({}, {'url': 'http://example.org'}, {'url': 'https://example.org', 'imageId': 'a'}):
            with self.assertRaises(ClothsyAPIError):
                build_tryon_payload(**{**PAIR, 'person': source})

    def test_idempotency_format(self):
        with self.assertRaises(ClothsyAPIError):
            build_tryon_payload(**PAIR, idempotency_key='short')

    def test_negative_or_missing_credit_response(self):
        for data in ({}, {'credits': -1}):
            self.send.return_value = reply(200, **data)
            with self.assertRaises(ClothsyAPIError):
                self.client.get_account_credits()

    def test_malformed_success(self):
        self.send.return_value = HttpResponse(200, b'bad json', {})
        with self.assertRaises(ClothsyAPIError) as err:
            self.client.get_account_credits()
        self.assertEqual(err.exception.status, 502)

    def test_upload_multipart(self):
        self.send.return_value = reply(201, id='img_a')
        self.assertEqual(self.client.upload_image(PNG)['id'], 'img_a')
        method, url, headers, body, _ = self.send.call_args.args
        self.assertTrue(method == 'POST' and url.endswith('/images'))
        self.assertIn('multipart/form-data', headers['Content-Type'])
        self.assertIn(b'name="file"', body)
        self.assertIn(PNG, body)

    def test_image_type_checks(self):
        self.assertEqual(validate_image_bytes(b'\xff\xd8\xff'), 'image/jpeg')
        for data in (b'', b'not png', b'\xff\xd8\xff'):
            with self.assertRaises(ClothsyAPIError):
                validate_image_bytes(data, 'image/png')

    def test_image_size_cap(self):
        with self.assertRaises(ClothsyAPIError) as err:
            validate_image_bytes(PNG + bytes(MAX_IMAGE_BYTES))
        self.assertEqual(err.exception.status, 413)

    def test_bad_base64(self):
        with self.assertRaises(ClothsyAPIError):
            decode_base64_image("???")

    def test_retry_reuses_request(self):
        self.send.side_effect = [reply(503), reply(202, id='job')]
        result = self.client.create_tryon(**PAIR)
        self.assertEqual(result['status'], 'pending')
        self.assertEqual(self.send.call_args_list[0], self.send.call_args_list[1])
        _, url, headers, body, _ = self.send.call_args.args
        self.assertTrue(url.endswith('/tryons'))
        self.assertEqual(headers['Idempotency-Key'], result['idempotencyKey'])
        self.assertEqual(json.loads(body), {'personImageId':'img_a','garmentImageId':'img_b','consent':True})

    def test_sync_endpoint(self):
        self.send.return_value = reply(200, status='success', id='job', resultUrl='https://example.org/render')
        self.assertEqual(self.client.create_tryon(**PAIR, sync=True)['status'], 'success')
        self.assertTrue(self.send.call_args.args[1].endswith('/tryons/sync'))

    def test_payment_error_not_retried(self):
        self.send.return_value = reply(402)
        with self.assertRaises(ClothsyAPIError) as err:
            self.client.create_tryon(**PAIR)
        self.assertEqual(err.exception.code, 'INSUFFICIENT_CREDITS')
        self.send.assert_called_once()

    def test_invalid_poll_id(self):
        with self.assertRaises(ClothsyAPIError):
            self.client.get_tryon('bad id')
        self.send.assert_not_called()


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.send = Mock()
        state = AppState(client_factory=lambda key, **opts: ClothsyClient(key, transport=self.send, **opts))
        server = create_server(port=0, state=state)
        self.addCleanup(server.server_close)
        thread = threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        self.port = server.server_port

    def request(self, path, body=None, status=200, **headers):
        c = HTTPConnection('127.0.0.1', self.port, timeout=4)
        try:
            c.request('GET' if body is None else 'POST', path,
                      json.dumps(body) if body is not None else None,
                      {'Content-Type':'application/json', **headers})
            r = c.getresponse()
            self.assertEqual(r.status, status)
            return json.loads(r.read())
        finally:
            c.close()

    def test_initial_demo(self):
        self.assertEqual(self.request('/api/health')['status'], 'ok')
        self.assertEqual(self.request('/api/config')['mode'], 'demo')
        self.request('/api/clothsy/account', status=401)
        self.send.assert_not_called()

    def test_no_consent_no_upload(self):
        data = self.request('/api/clothsy/tryon', {}, 400)
        self.assertEqual(data['code'], 'CONSENT_REQUIRED')
        self.send.assert_not_called()

    def test_cross_origin_rejected(self):
        self.request('/api/config/key', {}, 403, Origin='https://example.org')
        self.send.assert_not_called()

    def test_unverified_key_rejected(self):
        self.send.return_value = reply(401)
        self.request('/api/config/key', {'apiKey':secrets.token_hex(), 'verify':False}, 401)
        self.assertEqual(self.request('/api/config')['mode'], 'demo')

    def test_local_calculators(self):
        body = {'garment_id':COAT}
        self.assertIn('zones', self.request('/api/fit-analyze', body))
        self.assertIn('pairings', self.request('/api/capsule-analyze', body))
        self.assertIn('annual_savings_usd', self.request('/api/impact-calculate', {}))
        self.request('/api/fit-analyze', {}, 400)
        self.send.assert_not_called()

    def test_live_lifecycle_with_simulated_transport(self):
        self.send.side_effect = [
            reply(200, credits=3), reply(201, id='img_a'), reply(201, id='img_b'),
            reply(202, id='job'), reply(200, status='success', resultUrl='https://example.org/output'),
        ]
        key = secrets.token_hex()
        live = self.request('/api/config/key', {'apiKey':key, 'baseUrl':'https://example.org'})
        self.assertEqual(live['mode'], 'live')
        self.assertNotIn(key, json.dumps(live))
        self.assertNotIn(key, json.dumps(self.request('/api/config')))
        self.assertTrue(self.send.call_args.args[1].startswith('https://api.clothsyai.fabricvton.com/'))
        img = 'data:image/png;base64,' + base64.b64encode(PNG).decode()
        job = self.request('/api/clothsy/tryon', dict(personImageBase64=img, garmentImageBase64=img, consent=True), 202)
        self.assertEqual(self.request(job['pollEndpoint'])['status'], 'success')
        self.assertEqual(self.request('/api/config/key', {'apiKey':''})['mode'], 'demo')
        self.request('/api/clothsy/account', status=401)
