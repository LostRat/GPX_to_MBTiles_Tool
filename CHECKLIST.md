# Pre-Release Checklist

Use this checklist before pushing to GitHub and creating your first release.

## ✅ Code Quality

- [ ] All imports work (`python test_imports.py`)
- [ ] No hardcoded paths or personal information
- [ ] No API keys or passwords in code
- [ ] All TODOs addressed or documented
- [ ] Code follows consistent style

## ✅ Testing

- [ ] Import test passes
- [ ] CLI lists sources
- [ ] GUI (full) opens and works
- [ ] GUI (binary) opens and works
- [ ] Server starts without errors
- [ ] Binary builds successfully
- [ ] Built binary runs on clean Windows machine

## ✅ Documentation

- [ ] README.md is complete and accurate
- [ ] QUICKSTART.md has working examples
- [ ] All code paths documented
- [ ] Server setup guide is clear
- [ ] Examples run without errors
- [ ] No broken links in documentation

## ✅ Configuration

- [ ] `tile_sources.json` has valid sources
- [ ] `settings.json` has sensible defaults
- [ ] No personal server URLs in configs
- [ ] `.gitignore` is comprehensive
- [ ] License file is present

## ✅ Build System

- [ ] `requirements.txt` is complete
- [ ] `GPXTool.spec` bundles all needed files
- [ ] Binary includes config files
- [ ] Binary includes documentation
- [ ] Build process is documented

## ✅ Git & GitHub

- [ ] Git repository initialized
- [ ] `.gitignore` working correctly
- [ ] No large binary files committed
- [ ] No sensitive data in history
- [ ] Meaningful commit messages
- [ ] README displays correctly on GitHub

## ✅ Release Preparation

- [ ] Version number decided (e.g., v1.0.0)
- [ ] CHANGELOG.md created (optional)
- [ ] Release notes written
- [ ] Binary tested on target platforms
- [ ] Screenshots prepared (optional)
- [ ] Demo video created (optional)

## ✅ Legal & Licensing

- [ ] LICENSE file present (Apache 2.0)
- [ ] All dependencies' licenses compatible
- [ ] Attribution for tile sources included
- [ ] No copyrighted material without permission

## ✅ Security

- [ ] No hardcoded credentials
- [ ] No API keys in code
- [ ] Server has basic security (systemd user)
- [ ] Input validation in place
- [ ] No SQL injection vulnerabilities

## ✅ User Experience

- [ ] Error messages are helpful
- [ ] Progress indicators work
- [ ] Pause/cancel functionality works
- [ ] Help documentation is accessible
- [ ] Default settings are sensible

## ✅ Performance

- [ ] Large GPX files process without hanging
- [ ] Memory usage is reasonable
- [ ] Download progress updates smoothly
- [ ] Server handles multiple requests
- [ ] No obvious performance bottlenecks

## ✅ Compatibility

- [ ] Works on Windows 10/11
- [ ] Python 3.10+ supported
- [ ] Server works on Ubuntu 20.04/22.04
- [ ] Dependencies are available
- [ ] No platform-specific bugs

## ✅ Final Checks

- [ ] Project name is correct everywhere
- [ ] Contact information is current
- [ ] GitHub username is correct
- [ ] Repository description is clear
- [ ] Topics/tags are appropriate

## Pre-Push Commands

Run these before pushing:

```bash
# Test imports
python test_imports.py

# Check for sensitive data
git log --all --full-history --source --find-object=<SENSITIVE_STRING>

# Check file sizes
git ls-files | xargs ls -lh | sort -k5 -h -r | head -20

# Verify .gitignore
git status --ignored

# Check for TODOs
grep -r "TODO" --include="*.py" --include="*.md"
```

## Post-Push Verification

After pushing to GitHub:

- [ ] Repository is public/private as intended
- [ ] README displays correctly
- [ ] All files are present
- [ ] No sensitive data visible
- [ ] Issues are enabled
- [ ] Discussions are enabled (optional)
- [ ] Wiki is set up (optional)

## First Release Checklist

When creating v1.0.0:

- [ ] Tag created: `git tag -a v1.0.0 -m "First release"`
- [ ] Tag pushed: `git push origin v1.0.0`
- [ ] Release created on GitHub
- [ ] Binary uploaded to release
- [ ] Release notes are clear
- [ ] Installation instructions included
- [ ] Known issues documented

## Ongoing Maintenance

Set up for future:

- [ ] Issue templates created
- [ ] Pull request template created
- [ ] Contributing guidelines written
- [ ] Code of conduct added (optional)
- [ ] GitHub Actions for CI/CD (optional)
- [ ] Automated testing (optional)

---

## Quick Test Script

Save this as `pre_release_test.sh`:

```bash
#!/bin/bash
echo "Running pre-release tests..."

# Test imports
python test_imports.py || exit 1

# Test CLI
python src/cli/gpx_cli.py --list-sources || exit 1

# Check for sensitive data
if grep -r "password\|secret\|key" --include="*.py" --include="*.json" .; then
    echo "Warning: Found potential sensitive data"
    exit 1
fi

# Check file sizes
large_files=$(find . -type f -size +10M)
if [ ! -z "$large_files" ]; then
    echo "Warning: Large files found:"
    echo "$large_files"
fi

echo "All pre-release tests passed!"
```

Run with: `bash pre_release_test.sh`

---

**When all boxes are checked, you're ready to release!** 🚀
