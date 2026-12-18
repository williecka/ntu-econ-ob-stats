"""Check the automatic trigger window and fail-closed YouTube recovery."""
from datetime import datetime
import importlib.util
import json
from pathlib import Path
from unittest import TestCase, mock
from urllib.error import HTTPError

from scripts.weekly_due import prior_success

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('video_refresh', ROOT / 'site/refresh_videos.py')
video = importlib.util.module_from_spec(spec)
spec.loader.exec_module(video)
CHANNEL = video.CHANNELS['league'][1]
PLAYLIST = 'UU' + CHANNEL[2:]
TITLE = '台大經濟OB vs 永春TB 1205'
FEED = f"""<feed xmlns="{video.NS['a']}" xmlns:yt="{video.NS['yt']}">
<entry><yt:channelId>{CHANNEL}</yt:channelId><yt:videoId>RWbzQA9kTAs</yt:videoId>
<title>{TITLE}</title></entry></feed>"""


class TriggerTest(TestCase):
    def test_only_automatic_success_in_this_friday_window_counts(self):
        now = datetime.fromisoformat('2026-12-18T14:40:00+08:00')
        run = dict(id=42, head_branch='main', event='schedule', conclusion='success',
                   created_at='2026-12-18T01:17:00Z')
        self.assertEqual(prior_success([run], now), 42)
        self.assertEqual(prior_success([dict(run, event='push')], now), 42)
        for change in [dict(event='workflow_dispatch'), dict(conclusion='failure'),
                       dict(head_branch='dev'), dict(conclusion=None),
                       dict(created_at='2026-12-11T01:17:00Z'),
                       dict(created_at='2026-12-18T01:16:59Z')]:
            with self.subTest(change=change):
                self.assertIsNone(prior_success([dict(run, **change)], now))
        self.assertIsNone(prior_success([run], datetime.fromisoformat('2026-12-25T10:17:00+08:00')))

    def test_no_change_is_successful_and_recorded(self):
        from scripts import weekly_refresh
        with mock.patch.object(weekly_refresh, 'prepare', return_value=[]), \
                mock.patch('sys.argv', ['weekly_refresh.py', '--season', '2026']), \
                mock.patch.dict('os.environ', {'GITHUB_OUTPUT': 'output'}), \
                mock.patch('builtins.open', mock.mock_open()) as output, \
                mock.patch('builtins.print') as log:
            self.assertEqual(weekly_refresh.main(), 0)
            log.assert_called_with('REFRESH_VERIFIED', 0, '')
            output().write.assert_called_once_with('verified=true\n')


def unavailable():
    return HTTPError('test', 503, 'Unavailable', {}, None)


def uploads(count=15, owner=CHANNEL):
    rows = [{'lockupViewModel': {
        'contentType': 'LOCKUP_CONTENT_TYPE_VIDEO', 'contentId': f'{i:011d}',
        'metadata': {'lockupMetadataViewModel': {'title': {'content': TITLE}}},
        'owner': {'browseId': owner}
    }} for i in range(count)]
    return 'var ytInitialData = ' + json.dumps({'header': {'playlistId': PLAYLIST}, 'contents': rows})


@mock.patch.object(video.time, 'sleep', return_value=None)
class RecoveryTest(TestCase):
    def setUp(self):
        quiet = mock.patch.object(video, 'print', create=True)
        quiet.start()
        self.addCleanup(quiet.stop)

    def test_retry_and_equivalent_atom(self, _):
        for errors in (1, 2):
            with mock.patch.object(video, 'fetch', side_effect=[unavailable() for i in range(errors)]+[FEED]) as fetch:
                self.assertEqual(video.feed_rows('league')[0]['id'], 'RWbzQA9kTAs')
                if errors == 2:
                    self.assertIn('playlist_id='+PLAYLIST, fetch.call_args.args[0])

    def test_intermittent_empty_page_can_recover_but_not_persistent_failure(self, _):
        with mock.patch.object(video, 'fetch', side_effect=['', unavailable(), uploads()]):
            self.assertEqual(len(video.uploads_rows('league', PLAYLIST)), 15)
        with mock.patch.object(video, 'fetch', return_value='') as fetch:
            with self.assertRaises(ValueError):
                video.page_data('test')
            self.assertEqual(fetch.call_count, 3)
        with mock.patch.object(video, 'fetch', side_effect=HTTPError('test', 429, 'limit', {}, None)) as fetch:
            with self.assertRaises(HTTPError):
                video.page_data('test')
            self.assertEqual(fetch.call_count, 1)

    def test_both_feeds_down_require_full_verified_public_window(self, _):
        with mock.patch.object(video, 'fetch', side_effect=[unavailable() for i in range(3)]+[uploads()]):
            self.assertEqual(len(video.feed_rows('league')), 15)
        for page in (uploads(14), uploads(owner='foreign'), uploads().replace(PLAYLIST, 'foreign')):
            with mock.patch.object(video, 'fetch', side_effect=[unavailable() for i in range(3)]+[page]):
                with self.assertRaises(ValueError):
                    video.feed_rows('league')

    def test_wrong_channel_or_empty_feed_never_falls_back(self, _):
        for response in (FEED.replace(CHANNEL, 'foreign'), f'<feed xmlns="{video.NS["a"]}"/>'):
            with mock.patch.object(video, 'fetch', return_value=response) as fetch:
                with self.assertRaises(ValueError):
                    video.feed_rows('league')
                self.assertEqual(fetch.call_count, 1)

    def test_unresolved_source_prevents_video_write(self, _):
        with mock.patch.object(video, 'feed_rows', side_effect=unavailable()), \
                mock.patch.object(video, 'page_rows', return_value=[]), \
                mock.patch.object(video, 'league_schedule', return_value={}), \
                mock.patch.object(video, 'save') as save, mock.patch('sys.argv', ['refresh_videos.py']):
            self.assertEqual(video.main(), 2)
            save.assert_not_called()
