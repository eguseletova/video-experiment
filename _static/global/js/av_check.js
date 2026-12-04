// Port of the Qualtrics QID2 camera & microphone check.
// Qualtrics.SurveyEngine.setEmbeddedData("av_test_confirm", v) -> hidden form field.
// Test recordings stay in the browser and are never uploaded.
(function () {
  const previewCanvas = document.getElementById("previewCanvas");
  const blurCam = BlurCamera.create({ canvas: previewCanvas, badge: document.getElementById("blurBadge") });
  const testBtn = document.getElementById("testCameraBtn");
  const recordBtn = document.getElementById("recordTestBtn");
  const status = document.getElementById("statusMessage");
  const audioBar = document.getElementById("audioLevelBar");
  const playbackWrap = document.getElementById("playbackWrap");
  const playbackVideo = document.getElementById("playbackVideo");
  const prepEl = document.getElementById("prepCountdown");
  const timeEl = document.getElementById("timeRemaining");
  const progWrap = document.getElementById("recordProgressWrap");
  const progBar = document.getElementById("recordProgressBar");
  const framingGuide = document.getElementById("framingGuide");
  const avResult = document.getElementById("avResult");
  const avConfirmInput = document.getElementById("avConfirmInput");
  const avAttempts = document.getElementById("avAttempts");
  const avMicPeak = document.getElementById("avMicPeak");
  const avVideoOk = document.getElementById("avVideoOk");
  // Detection thresholds: mic level 0-100 (speech is typically 15+), and the
  // camera picture must be neither black nor frozen.
  const MIC_THRESHOLD = 6, BRIGHTNESS_MIN = 8, MOTION_MIN = 0.4;
  let micLevel = 0, micPeak = 0, attempts = 0, frameSamples = [], sampleId = null;
  const nextBtn = document.getElementById("NextButton");

  let stream = null;
  let audioContext = null, analyser = null, micSource = null, rafId = null;
  let recorder = null, chunks = [], testBlobUrl = null;
  let prepTimerId = null, barRafId = null;

  function hideNextButton() { if (nextBtn) { nextBtn.style.display = "none"; nextBtn.disabled = true; } }
  function showNextButton() { if (nextBtn) { nextBtn.style.display = ""; nextBtn.disabled = false; } }
  function setStatus(msg) { if (status) status.textContent = msg; }

  function resetConfirmUI() {
    if (avResult) { avResult.style.display = "none"; avResult.textContent = ""; }
    if (avConfirmInput) avConfirmInput.value = "";
    hideNextButton();
  }

  // Sample the preview: mean brightness, and change between frames (a frozen or
  // black picture means the camera is not really working).
  const probe = document.createElement("canvas");
  probe.width = 32; probe.height = 24;
  const pctx = probe.getContext("2d", { willReadFrequently: true });
  let lastFrame = null;
  function sampleFrame() {
    try {
      pctx.drawImage(previewCanvas, 0, 0, 32, 24);
      const d = pctx.getImageData(0, 0, 32, 24).data;
      let sum = 0, diff = 0;
      const lum = new Float32Array(32 * 24);
      for (let i = 0, j = 0; i < d.length; i += 4, j++) {
        lum[j] = (d[i] + d[i + 1] + d[i + 2]) / 3;
        sum += lum[j];
        if (lastFrame) diff += Math.abs(lum[j] - lastFrame[j]);
      }
      frameSamples.push({ bright: sum / lum.length, motion: lastFrame ? diff / lum.length : null });
      lastFrame = lum;
    } catch (e) {}
  }

  function evaluateTest() {
    const bright = frameSamples.length ? Math.max(...frameSamples.map(f => f.bright)) : 0;
    const motions = frameSamples.map(f => f.motion).filter(m => m !== null);
    const motion = motions.length ? Math.max(...motions) : 0;
    const videoOk = bright >= BRIGHTNESS_MIN && motion >= MOTION_MIN;
    const micOk = micPeak >= MIC_THRESHOLD;
    avAttempts.value = attempts;
    avMicPeak.value = Math.round(micPeak * 10) / 10;
    avVideoOk.value = videoOk ? "True" : "False";
    avResult.style.display = "block";
    if (videoOk && micOk) {
      avConfirmInput.value = "yes";
      avResult.style.background = "#ecfdf5"; avResult.style.color = "#065f46";
      avResult.textContent = "✓ Camera and microphone detected. You can continue.";
      showNextButton();
    } else {
      avConfirmInput.value = "";
      avResult.style.background = "#fef2f2"; avResult.style.color = "#991b1b";
      const what = !videoOk && !micOk ? "camera picture and no sound" : (!videoOk ? "camera picture" : "sound");
      avResult.textContent = "We could not detect any " + what + ". Please check your " +
        (!videoOk && !micOk ? "camera and microphone" : (!videoOk ? "camera" : "microphone (and speak while recording)")) +
        ", then record another test.";
      hideNextButton();
    }
  }

  if (recordBtn) { recordBtn.style.display = "none"; recordBtn.disabled = true; }
  hideNextButton();
  resetConfirmUI();

  function bestMimeType() {
    const c = ["video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm", "video/mp4"];
    return c.find(t => window.MediaRecorder && MediaRecorder.isTypeSupported(t)) || "";
  }

  function startAudioMeter() {
    if (!audioContext) audioContext = new (window.AudioContext || window.webkitAudioContext)();
    analyser = audioContext.createAnalyser();
    analyser.fftSize = 256;
    micSource = audioContext.createMediaStreamSource(stream);
    micSource.connect(analyser);
    const data = new Uint8Array(analyser.frequencyBinCount);
    const tick = () => {
      analyser.getByteFrequencyData(data);
      let sum = 0;
      for (let i = 0; i < data.length; i++) sum += data[i];
      const pct = Math.min(100, (sum / data.length) * 2);
      if (audioBar) audioBar.style.width = pct + "%";
      micLevel = pct;
      if (recorder && recorder.state === "recording") micPeak = Math.max(micPeak, pct);
      rafId = requestAnimationFrame(tick);
    };
    tick();
  }

  async function testCameraAndMic() {
    try {
      setStatus("Requesting camera and microphone permission...");
      stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
      startAudioMeter();
      setStatus("Loading background blur…");
      await blurCam.start(stream);
      if (recordBtn) { recordBtn.style.display = "inline-block"; recordBtn.disabled = false; }
      setStatus("Camera connected. You can now record a 5-second test.");
    } catch (err) {
      console.error(err);
      setStatus("Could not access camera/microphone. Please allow permissions and try again.");
      if (recordBtn) { recordBtn.disabled = true; recordBtn.style.display = "none"; }
    }
  }

  function resetPrepAndProgressUI() {
    if (prepEl) { prepEl.style.display = "none"; prepEl.textContent = ""; }
    if (timeEl) { timeEl.style.display = "none"; timeEl.textContent = ""; }
    if (progWrap) progWrap.style.display = "none";
    if (progBar) progBar.style.width = "100%";
    if (prepTimerId) { clearInterval(prepTimerId); prepTimerId = null; }
    if (barRafId) { cancelAnimationFrame(barRafId); barRafId = null; }
  }

  function clearTestRecording() {
    chunks = [];
    if (testBlobUrl) { URL.revokeObjectURL(testBlobUrl); testBlobUrl = null; }
    if (playbackVideo) { playbackVideo.removeAttribute("src"); playbackVideo.load(); }
    if (playbackWrap) playbackWrap.style.display = "none";
    resetConfirmUI();
  }

  function startProgressBar(durationMs) {
    progWrap.style.display = "block";
    progBar.style.width = "100%";
    timeEl.style.display = "block";
    const start = Date.now();
    const tick = () => {
      const remainingMs = Math.max(0, durationMs - (Date.now() - start));
      timeEl.textContent = Math.ceil(remainingMs / 1000) + " seconds remaining";
      progBar.style.width = (remainingMs / durationMs) * 100 + "%";
      if (remainingMs > 0 && recorder && recorder.state === "recording") {
        barRafId = requestAnimationFrame(tick);
      } else if (recorder && recorder.state === "recording") {
        recorder.stop();
      }
    };
    barRafId = requestAnimationFrame(tick);
  }

  function startRecordingNow() {
    if (framingGuide) framingGuide.style.display = "none";
    setStatus("Recording…");
    chunks = [];
    const mimeType = bestMimeType();
    const out = new MediaStream([
      ...blurCam.captureStream(30).getVideoTracks(),
      ...stream.getAudioTracks(),
    ]);
    recorder = new MediaRecorder(out, mimeType ? { mimeType } : undefined);
    recorder.ondataavailable = (e) => { if (e.data && e.data.size > 0) chunks.push(e.data); };
    recorder.onstop = () => {
      if (sampleId) { clearInterval(sampleId); sampleId = null; }
      if (framingGuide) framingGuide.style.display = "block";
      resetPrepAndProgressUI();
      const blob = new Blob(chunks, { type: recorder.mimeType || "video/webm" });
      testBlobUrl = URL.createObjectURL(blob);
      if (playbackVideo) playbackVideo.src = testBlobUrl;
      if (playbackWrap) playbackWrap.style.display = "block";
      if (playbackVideo) playbackVideo.play().catch(() => {});
      evaluateTest();
      setStatus("Test recording complete. Replay above if you'd like.");
      if (recordBtn) recordBtn.disabled = false;
      if (testBtn) testBtn.disabled = false;
    };
    micPeak = 0; frameSamples = []; lastFrame = null; attempts += 1;
    recorder.start();
    sampleId = setInterval(sampleFrame, 200);
    startProgressBar(5000);
  }

  function recordFiveSecondTest() {
    if (!stream) { setStatus("Please click 'Test Camera & Microphone' first."); return; }
    if (!window.MediaRecorder) {
      setStatus("Your browser does not support in-browser recording (MediaRecorder). Try Chrome or Firefox.");
      return;
    }
    clearTestRecording();
    resetPrepAndProgressUI();
    if (recordBtn) recordBtn.disabled = true;
    if (testBtn) testBtn.disabled = true;
    let prep = 3;
    prepEl.style.display = "block";
    prepEl.textContent = "Recording in " + prep + "...";
    prepTimerId = setInterval(() => {
      prep -= 1;
      if (prep > 0) {
        prepEl.textContent = "Recording in " + prep + "...";
      } else {
        clearInterval(prepTimerId);
        prepTimerId = null;
        prepEl.style.display = "none";
        prepEl.textContent = "";
        startRecordingNow();
      }
    }, 1000);
  }

  // Exit experiment (technical problems): warning pop-up, then leave
  const exitModal = document.getElementById("exitModal");
  document.getElementById("exitBtn").addEventListener("click", () => { exitModal.style.display = "flex"; });
  document.getElementById("exitCancel").addEventListener("click", () => { exitModal.style.display = "none"; });
  document.getElementById("exitConfirm").addEventListener("click", () => {
    avConfirmInput.value = "tech_exit";
    avAttempts.value = attempts;
    document.getElementById("form").submit();
  });
  if (testBtn) testBtn.addEventListener("click", testCameraAndMic);
  if (recordBtn) recordBtn.addEventListener("click", recordFiveSecondTest);

  window.addEventListener("pagehide", function () {
    try {
      resetPrepAndProgressUI();
      if (rafId) cancelAnimationFrame(rafId);
      blurCam.stop();
      if (stream) stream.getTracks().forEach(t => t.stop());
      if (audioContext) audioContext.close().catch(() => {});
    } catch (e) {}
  });
})();
