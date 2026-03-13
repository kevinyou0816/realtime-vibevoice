# 09. Release Checklist

## 1) Pre-release Checks

- [ ] Update `requirements.txt`
- [ ] Update README/development documentation
- [ ] Smoke test main paths

## 2) Feature Verification

- [ ] Model loads
- [ ] Real-time microphone transcription works
- [ ] File upload transcription works
- [ ] Runtime status panel updates

## 3) Reliability Checks

- [ ] Monitor memory/latency over 10+ minutes of continuous use
- [ ] Confirm `queue_size` does not continuously increase
- [ ] Verify `last_error` is populated on errors

## 4) Example Pre-release Run

```bash
python app.py --autoload --debug-asr
```

## 5) Release Notes Template

```markdown
## Changes
- 

## Fixes
- 

## Known Issues
- 
```
