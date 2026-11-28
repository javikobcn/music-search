import os
import unittest

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch, AsyncMock

from fastapi.testclient import TestClient

with patch.dict(
    os.environ,
    {"TELEGRAM_BOT_TOKEN": "123456:TEST_TOKEN"},
):
    from app import main
    from app import telegram_bot as bot


class BackendSecurityTests(unittest.TestCase):

    def setUp(self):
        env = patch.dict(
            os.environ,
            {
                "MUSIC_SEARCH_API_KEY": "test-api-key",
                "SLSKD_WEBHOOK_TOKEN": "test-webhook-token",
                "TELEGRAM_BOT_TOKEN": "123456:TEST_TOKEN",
                "TELEGRAM_ALLOWED_USER_ID": "123456",
            },
        )

        env.start()
        self.addCleanup(env.stop)

        self.client = TestClient(main.app)
        self.addCleanup(self.client.close)

        self.headers = {
            "X-API-Key": "test-api-key",
        }

    def test_public_health_endpoint(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_missing_and_invalid_api_key(self):
        for headers in (
            {},
            {"X-API-Key": "invalid"},
        ):
            with self.subTest(headers=headers):
                response = self.client.get(
                    "/queue", headers=headers
                )
                self.assertEqual(
                    response.status_code, 401
                )

    def test_valid_api_key(self):
        with patch.object(
            main, "queue", return_value=[]
        ):
            response = self.client.get(
                "/queue", headers=self.headers
            )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), [])

    def test_write_operations_require_authentication(self):
        response = self.client.post(
            "/search-and-download",
            json={
                "artist": "Queen",
                "track": "Test",
            },
        )

        self.assertEqual(response.status_code, 401)

        response = self.client.delete(
            "/downloads/test-id"
        )

        self.assertEqual(response.status_code, 401)

    def test_missing_server_configuration(self):
        with patch.dict(
            os.environ,
            {"MUSIC_SEARCH_API_KEY": ""},
        ):
            response = self.client.get(
                "/queue", headers=self.headers
            )

            self.assertEqual(response.status_code, 503)

    def test_webhook_rejects_invalid_tokens(self):
        for headers in (
            {},
            {
                "X-SLSKD-Webhook-Token": "invalid",
            },
            self.headers,
        ):
            with self.subTest(headers=headers):
                response = self.client.post(
                    "/slskd/private-message",
                    json={},
                    headers=headers,
                )

                self.assertEqual(
                    response.status_code, 401
                )

    def test_authorized_webhook(self):
        with patch.object(
            main.requests, "post"
        ) as telegram_request:

            response = self.client.post(
                "/slskd/private-message",
                json={
                    "username": "test",
                    "message": "hello",
                },
                headers={
                    "X-SLSKD-Webhook-Token":
                    "test-webhook-token",
                },
            )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                response.json()["status"], "ok"
            )

            telegram_request.assert_called_once()

    def test_webhook_token_cannot_access_api(self):
        response = self.client.get(
            "/queue",
            headers={
                "X-API-Key": "test-webhook-token",
            },
        )

        self.assertEqual(response.status_code, 401)


    def test_native_nested_webhook(self):
        for payload in (
            {
                "message": {
                    "username": "demo_user",
                    "message": "Hola desde Soulseek",
                },
            },
            {
                "Message": {
                    "Username": "demo_user",
                    "Text": "Hola desde Soulseek",
                },
            },
        ):
            with self.subTest(payload=payload):
                with patch.object(
                    main.requests, "post"
                ) as telegram_request:

                    response = self.client.post(
                        "/slskd/private-message",
                        json=payload,
                        headers={
                            "X-SLSKD-Webhook-Token":
                            "test-webhook-token",
                        },
                    )

                    self.assertEqual(
                        response.status_code, 200
                    )

                    telegram_request.assert_called_once()

                    text = telegram_request.call_args.kwargs[
                        "json"
                    ]["text"]

                    self.assertIn("demo_user", text)
                    self.assertIn(
                        "Hola desde Soulseek", text
                    )

    def test_legacy_flat_webhook_content(self):
        with patch.object(
            main.requests, "post"
        ) as telegram_request:

            response = self.client.post(
                "/slskd/private-message",
                json={
                    "username": "legacy_user",
                    "message": "Mensaje de prueba",
                },
                headers={
                    "X-SLSKD-Webhook-Token":
                    "test-webhook-token",
                },
            )

            self.assertEqual(response.status_code, 200)

            text = telegram_request.call_args.kwargs[
                "json"
            ]["text"]

            self.assertIn("legacy_user", text)
            self.assertIn("Mensaje de prueba", text)


class BotSecurityTests(unittest.IsolatedAsyncioTestCase):

    async def test_api_get_sends_key(self):
        with patch.object(
            bot,
            "MUSIC_SEARCH_API_KEY",
            "test-api-key",
        ), patch.object(
            bot.requests, "get"
        ) as mock_get:

            mock_get.return_value.json.return_value = []

            await bot.api_get("/queue")

            self.assertEqual(
                mock_get.call_args.kwargs["headers"],
                {"X-API-Key": "test-api-key"},
            )

    async def test_api_post_sends_key(self):
        with patch.object(
            bot,
            "MUSIC_SEARCH_API_KEY",
            "test-api-key",
        ), patch.object(
            bot.requests, "post"
        ) as mock_post:

            mock_post.return_value.json.return_value = {}

            await bot.api_post("/test", {})

            self.assertEqual(
                mock_post.call_args.kwargs["headers"],
                {"X-API-Key": "test-api-key"},
            )


class OptionalYouTubeTests(unittest.IsolatedAsyncioTestCase):

    async def check_missing_key(self, playlist_id):

        message = SimpleNamespace(
            text="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            date=datetime.now(timezone.utc),
            reply_text=AsyncMock(),
        )

        update = SimpleNamespace(
            message=message,
            effective_chat=None,
            effective_user=None,
        )

        context = SimpleNamespace(user_data={})

        with patch.object(
            bot, "YOUTUBE_API_KEY", ""
        ), patch.object(
            bot,
            "extract_youtube_playlist_id",
            return_value=playlist_id,
        ), patch.object(
            bot,
            "get_youtube_playlist",
            new_callable=AsyncMock,
        ) as playlist_request, patch.object(
            bot,
            "get_youtube_video_snippet",
            new_callable=AsyncMock,
        ) as video_request:

            await bot.run_text_search(
                update, context, "normal"
            )

            playlist_request.assert_not_awaited()
            video_request.assert_not_awaited()

            message.reply_text.assert_awaited_once()

            self.assertIn(
                "YOUTUBE_API_KEY",
                message.reply_text.call_args.args[0],
            )

    async def test_playlist_without_youtube_key(self):
        await self.check_missing_key("PLtest")

    async def test_video_without_youtube_key(self):
        await self.check_missing_key(None)


if __name__ == "__main__":
    unittest.main()
