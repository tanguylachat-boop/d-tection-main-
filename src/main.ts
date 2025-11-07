/**
 * Biometric Hand Scanner - Main Application
 * Vite + TypeScript + MediaPipe HandLandmarker
 *
 * Features:
 * - 9:16 portrait video (1080x1920 or 720x1280 fallback)
 * - Real-time hand detection with MediaPipe
 * - Futuristic HUD with animations
 * - State machine: idle → verifying → success
 * - Premium post-recognition animations (flash, rings, particles, scan lines)
 * - Canvas recording with MediaRecorder
 */

import { FilesetResolver, HandLandmarker, HandLandmarkerResult } from '@mediapipe/tasks-vision';

// ============================================================================
// CONFIGURATION & CONSTANTS
// ============================================================================

const WIDTH = 720;
const HEIGHT = 1280;
const WIDTH_HD = 1080;
const HEIGHT_HD = 1920;
const VERIFY_SECONDS = 3; // Duration of verification state
const HAND_DETECTION_DEBOUNCE = 200; // ms to wait before entering verifying state

// HUD Colors
const COLOR_CYAN = '#00d4ff';
const COLOR_RED = '#ff4757';
const COLOR_WHITE = '#ffffff';
const COLOR_GREEN = '#00ff88';
const COLOR_PROGRESS = '#00ff88';

// MediaPipe CDN
const WASM_PATH = 'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@latest/wasm';
const MODEL_PATH = 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task';

// ============================================================================
// TYPES & INTERFACES
// ============================================================================

type State = 'idle' | 'verifying' | 'success';

interface Ring {
  radius: number;
  maxRadius: number;
  alpha: number;
  speed: number;
}

interface Particle {
  x: number;
  y: number;
  vx: number;
  vy: number;
  alpha: number;
  size: number;
}

interface ScanLine {
  y: number;
  speed: number;
}

// ============================================================================
// GLOBAL STATE
// ============================================================================

let canvas: HTMLCanvasElement;
let ctx: CanvasRenderingContext2D;
let video: HTMLVideoElement;
let handLandmarker: HandLandmarker;
let animationFrameId: number;

let state: State = 'idle';
let handDetectedTime: number | null = null;
let verifyStartTime: number | null = null;
let successStartTime: number | null = null;

// Recording state
let mediaRecorder: MediaRecorder | null = null;
let recordedChunks: Blob[] = [];
let isRecording = false;
let autoStopRecordingTimeout: number | null = null;

// Animation state
let rotationAngle = 0;
let rings: Ring[] = [];
let particles: Particle[] = [];
let scanLines: ScanLine[] = [];
let flashAlpha = 0;
let showAccessGranted = false;

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

function easeOutQuad(t: number): number {
  return t * (2 - t);
}

function randomRange(min: number, max: number): number {
  return Math.random() * (max - min) + min;
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

// ============================================================================
// CAMERA INITIALIZATION
// ============================================================================

async function initCamera(): Promise<void> {
  video = document.createElement('video');
  video.autoplay = true;
  video.playsInline = true;

  try {
    // Try HD resolution first (1080x1920)
    let stream = await getUserMediaWithFallback(WIDTH_HD, HEIGHT_HD);

    if (!stream) {
      // Fallback to standard resolution (720x1280)
      console.log('HD resolution not available, falling back to 720x1280');
      stream = await getUserMediaWithFallback(WIDTH, HEIGHT);
    }

    if (!stream) {
      throw new Error('Could not access camera with any resolution');
    }

    video.srcObject = stream;
    await video.play();

    // Set canvas size based on actual video resolution
    const track = stream.getVideoTracks()[0];
    const settings = track.getSettings();
    canvas.width = settings.width || WIDTH;
    canvas.height = settings.height || HEIGHT;

    updateStatusText('Camera initialized successfully');
  } catch (error) {
    console.error('Camera initialization error:', error);
    updateStatusText('❌ Camera access denied or not available');
    throw error;
  }
}

async function getUserMediaWithFallback(
  width: number,
  height: number
): Promise<MediaStream | null> {
  try {
    return await navigator.mediaDevices.getUserMedia({
      video: {
        width: { ideal: width },
        height: { ideal: height },
        facingMode: 'user'
      },
      audio: false
    });
  } catch (error) {
    console.warn(`Failed to get ${width}x${height} resolution:`, error);
    return null;
  }
}

// ============================================================================
// MEDIAPIPE INITIALIZATION
// ============================================================================

async function initHandLandmarker(): Promise<void> {
  try {
    updateStatusText('Loading hand detection model...');

    const vision = await FilesetResolver.forVisionTasks(WASM_PATH);

    handLandmarker = await HandLandmarker.createFromOptions(vision, {
      baseOptions: {
        modelAssetPath: MODEL_PATH,
        delegate: 'GPU'
      },
      numHands: 1,
      runningMode: 'VIDEO',
      minHandDetectionConfidence: 0.5,
      minHandPresenceConfidence: 0.5,
      minTrackingConfidence: 0.5
    });

    updateStatusText('Hand detection ready');
  } catch (error) {
    console.error('HandLandmarker initialization error:', error);
    updateStatusText('❌ Failed to load hand detection model');
    throw error;
  }
}

// ============================================================================
// HUD DRAWING FUNCTIONS
// ============================================================================

function drawHUD(): void {
  const centerX = canvas.width / 2;
  const centerY = canvas.height / 2;

  // Frame dimensions (62% width, 52% height)
  const frameWidth = canvas.width * 0.62;
  const frameHeight = canvas.height * 0.52;
  const frameX = centerX - frameWidth / 2;
  const frameY = centerY - frameHeight / 2;

  // Draw cyan rectangular frame
  ctx.strokeStyle = COLOR_CYAN;
  ctx.lineWidth = 3;
  ctx.strokeRect(frameX, frameY, frameWidth, frameHeight);

  // Draw animated rotating arc
  const arcRadius = 80;
  const arcStartAngle = rotationAngle;
  const arcEndAngle = rotationAngle + (Math.PI * 1.5); // 270 degrees

  ctx.beginPath();
  ctx.arc(centerX, centerY, arcRadius, arcStartAngle, arcEndAngle);
  ctx.strokeStyle = COLOR_CYAN;
  ctx.lineWidth = 4;
  ctx.stroke();

  // Corner decorations
  drawCornerDecorations(frameX, frameY, frameWidth, frameHeight);

  // Bottom banner with text
  drawBottomBanner();

  // State-specific UI
  drawStateUI();
}

function drawCornerDecorations(x: number, y: number, w: number, h: number): void {
  const cornerSize = 20;
  ctx.strokeStyle = COLOR_CYAN;
  ctx.lineWidth = 2;

  // Top-left
  ctx.beginPath();
  ctx.moveTo(x, y + cornerSize);
  ctx.lineTo(x, y);
  ctx.lineTo(x + cornerSize, y);
  ctx.stroke();

  // Top-right
  ctx.beginPath();
  ctx.moveTo(x + w - cornerSize, y);
  ctx.lineTo(x + w, y);
  ctx.lineTo(x + w, y + cornerSize);
  ctx.stroke();

  // Bottom-left
  ctx.beginPath();
  ctx.moveTo(x, y + h - cornerSize);
  ctx.lineTo(x, y + h);
  ctx.lineTo(x + cornerSize, y + h);
  ctx.stroke();

  // Bottom-right
  ctx.beginPath();
  ctx.moveTo(x + w - cornerSize, y + h);
  ctx.lineTo(x + w, y + h);
  ctx.lineTo(x + w, y + h - cornerSize);
  ctx.stroke();
}

function drawBottomBanner(): void {
  const bannerHeight = 80;
  const bannerY = canvas.height - bannerHeight;

  // Semi-transparent background
  ctx.fillStyle = 'rgba(0, 0, 0, 0.35)';
  ctx.fillRect(0, bannerY, canvas.width, bannerHeight);

  // Text
  ctx.fillStyle = COLOR_WHITE;
  ctx.font = 'bold 16px sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('Place hand inside the box', canvas.width / 2, bannerY + bannerHeight / 2);
}

function drawStateUI(): void {
  const centerX = canvas.width / 2;
  const centerY = canvas.height / 2;

  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';

  if (state === 'idle') {
    ctx.fillStyle = COLOR_CYAN;
    ctx.font = 'bold 24px sans-serif';
    ctx.fillText('Waiting for hand...', centerX, centerY + 150);
  } else if (state === 'verifying' && verifyStartTime) {
    const elapsed = performance.now() - verifyStartTime;
    const progress = Math.min(elapsed / (VERIFY_SECONDS * 1000), 1);

    // "Verifying..." text
    ctx.fillStyle = COLOR_CYAN;
    ctx.font = 'bold 28px sans-serif';
    ctx.fillText('Verifying...', centerX, centerY + 150);

    // Progress bar
    const barWidth = 640;
    const barHeight = 12;
    const barX = centerX - barWidth / 2;
    const barY = centerY + 190;

    // Background
    ctx.fillStyle = 'rgba(255, 255, 255, 0.2)';
    ctx.fillRect(barX, barY, barWidth, barHeight);

    // Progress
    ctx.fillStyle = COLOR_PROGRESS;
    ctx.fillRect(barX, barY, barWidth * progress, barHeight);

    // Border
    ctx.strokeStyle = COLOR_CYAN;
    ctx.lineWidth = 2;
    ctx.strokeRect(barX, barY, barWidth, barHeight);
  } else if (state === 'success' && showAccessGranted) {
    ctx.fillStyle = COLOR_GREEN;
    ctx.font = 'bold 36px sans-serif';
    ctx.fillText('Access Granted ✅', centerX, centerY + 150);
  }
}

function drawLandmarks(landmarks: { x: number; y: number }[]): void {
  const tipIndices = [4, 8, 12, 16, 20]; // Thumb, index, middle, ring, pinky tips

  landmarks.forEach((landmark, index) => {
    const x = landmark.x * canvas.width;
    const y = landmark.y * canvas.height;

    const isTip = tipIndices.includes(index);
    ctx.fillStyle = isTip ? COLOR_RED : COLOR_WHITE;
    ctx.beginPath();
    ctx.arc(x, y, isTip ? 6 : 3, 0, Math.PI * 2);
    ctx.fill();
  });

  // Draw connections between landmarks
  drawHandConnections(landmarks);
}

function drawHandConnections(landmarks: { x: number; y: number }[]): void {
  const connections = [
    [0, 1], [1, 2], [2, 3], [3, 4], // Thumb
    [0, 5], [5, 6], [6, 7], [7, 8], // Index
    [0, 9], [9, 10], [10, 11], [11, 12], // Middle
    [0, 13], [13, 14], [14, 15], [15, 16], // Ring
    [0, 17], [17, 18], [18, 19], [19, 20], // Pinky
    [5, 9], [9, 13], [13, 17] // Palm
  ];

  ctx.strokeStyle = 'rgba(255, 255, 255, 0.5)';
  ctx.lineWidth = 2;

  connections.forEach(([start, end]) => {
    const startPoint = landmarks[start];
    const endPoint = landmarks[end];

    ctx.beginPath();
    ctx.moveTo(startPoint.x * canvas.width, startPoint.y * canvas.height);
    ctx.lineTo(endPoint.x * canvas.width, endPoint.y * canvas.height);
    ctx.stroke();
  });
}

// ============================================================================
// POST-SUCCESS ANIMATIONS
// ============================================================================

function initSuccessAnimation(): void {
  // Flash
  flashAlpha = 1;

  // Rings
  rings = [];
  for (let i = 0; i < 4; i++) {
    rings.push({
      radius: 50 + i * 30,
      maxRadius: 800 + i * 100,
      alpha: 1 - i * 0.15,
      speed: 800 + i * 100
    });
  }

  // Particles
  particles = [];
  const numParticles = 30;
  for (let i = 0; i < numParticles; i++) {
    const angle = (Math.PI * 2 * i) / numParticles;
    const speed = randomRange(150, 300);
    particles.push({
      x: canvas.width / 2,
      y: canvas.height / 2,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed,
      alpha: 1,
      size: randomRange(3, 6)
    });
  }

  // Scan lines
  scanLines = [];
  for (let i = 0; i < 3; i++) {
    scanLines.push({
      y: -50 - i * 100,
      speed: randomRange(1000, 1500)
    });
  }

  showAccessGranted = true;
}

function updateSuccessAnimation(deltaTime: number): void {
  const dt = deltaTime / 1000; // Convert to seconds

  // Update flash (fade out quickly)
  if (flashAlpha > 0) {
    flashAlpha -= dt * 10; // Fade out in ~100ms
    flashAlpha = Math.max(0, flashAlpha);
  }

  // Update rings
  rings = rings.filter(ring => {
    ring.radius += ring.speed * dt;
    ring.alpha -= dt * 0.8;
    return ring.alpha > 0 && ring.radius < ring.maxRadius;
  });

  // Update particles
  particles = particles.filter(particle => {
    particle.x += particle.vx * dt;
    particle.y += particle.vy * dt;
    particle.vx *= 0.98; // Friction
    particle.vy *= 0.98;
    particle.alpha -= dt * 1.5;
    return particle.alpha > 0;
  });

  // Update scan lines
  scanLines = scanLines.filter(line => {
    line.y += line.speed * dt;
    return line.y < canvas.height + 50;
  });
}

function drawSuccessAnimation(): void {
  // Draw flash
  if (flashAlpha > 0) {
    ctx.fillStyle = `rgba(255, 255, 255, ${flashAlpha})`;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
  }

  // Draw rings
  const centerX = canvas.width / 2;
  const centerY = canvas.height / 2;

  rings.forEach(ring => {
    ctx.beginPath();
    ctx.arc(centerX, centerY, ring.radius, 0, Math.PI * 2);
    ctx.strokeStyle = `rgba(0, 255, 136, ${ring.alpha * 0.7})`;
    ctx.lineWidth = 3;
    ctx.stroke();
  });

  // Draw particles
  particles.forEach(particle => {
    ctx.fillStyle = `rgba(0, 212, 255, ${particle.alpha})`;
    ctx.beginPath();
    ctx.arc(particle.x, particle.y, particle.size, 0, Math.PI * 2);
    ctx.fill();
  });

  // Draw scan lines
  scanLines.forEach(line => {
    ctx.fillStyle = 'rgba(0, 212, 255, 0.06)';
    ctx.fillRect(0, line.y, canvas.width, 3);
    ctx.fillStyle = 'rgba(0, 212, 255, 0.15)';
    ctx.fillRect(0, line.y + 1, canvas.width, 1);
  });
}

// ============================================================================
// STATE MACHINE
// ============================================================================

function updateState(hasHand: boolean, now: number): void {
  switch (state) {
    case 'idle':
      if (hasHand) {
        if (!handDetectedTime) {
          handDetectedTime = now;
        } else if (now - handDetectedTime >= HAND_DETECTION_DEBOUNCE) {
          // Transition to verifying
          state = 'verifying';
          verifyStartTime = now;
          handDetectedTime = null;
          updateStatusText('Verifying hand...');
        }
      } else {
        handDetectedTime = null;
      }
      break;

    case 'verifying':
      if (!hasHand) {
        // Hand lost, go back to idle
        state = 'idle';
        verifyStartTime = null;
        updateStatusText('Hand lost, please try again');
      } else if (verifyStartTime && now - verifyStartTime >= VERIFY_SECONDS * 1000) {
        // Verification complete
        state = 'success';
        successStartTime = now;
        initSuccessAnimation();
        updateStatusText('Access granted!');

        // Auto-stop recording 1s after success
        if (isRecording) {
          autoStopRecordingTimeout = window.setTimeout(() => {
            stopRecording();
          }, 1000);
        }
      }
      break;

    case 'success':
      if (successStartTime && now - successStartTime >= 2000) {
        // Return to idle after 2s
        state = 'idle';
        successStartTime = null;
        showAccessGranted = false;
        rings = [];
        particles = [];
        scanLines = [];
        updateStatusText('Ready for next scan');
      }
      break;
  }
}

// ============================================================================
// RECORDING FUNCTIONS
// ============================================================================

function startRecording(): void {
  if (isRecording) return;

  try {
    recordedChunks = [];
    const stream = canvas.captureStream(30);

    // Try VP9 first, fallback to default webm
    const options = [
      { mimeType: 'video/webm;codecs=vp9' },
      { mimeType: 'video/webm' }
    ];

    let recorder: MediaRecorder | null = null;
    for (const option of options) {
      if (MediaRecorder.isTypeSupported(option.mimeType)) {
        recorder = new MediaRecorder(stream, option);
        break;
      }
    }

    if (!recorder) {
      throw new Error('No supported MediaRecorder format');
    }

    mediaRecorder = recorder;

    mediaRecorder.ondataavailable = (event: BlobEvent) => {
      if (event.data.size > 0) {
        recordedChunks.push(event.data);
      }
    };

    mediaRecorder.onstop = () => {
      const blob = new Blob(recordedChunks, { type: 'video/webm' });
      const url = URL.createObjectURL(blob);

      // Auto-download
      const a = document.createElement('a');
      a.href = url;
      a.download = 'biometric-hand-scanner.webm';
      a.click();

      URL.revokeObjectURL(url);
      updateStatusText('Recording saved!');
    };

    mediaRecorder.start();
    isRecording = true;

    updateButtonStates();
    updateStatusText('Recording started');
  } catch (error) {
    console.error('Recording start error:', error);
    updateStatusText('❌ Recording failed to start');
  }
}

function stopRecording(): void {
  if (!isRecording || !mediaRecorder) return;

  if (autoStopRecordingTimeout) {
    clearTimeout(autoStopRecordingTimeout);
    autoStopRecordingTimeout = null;
  }

  mediaRecorder.stop();
  isRecording = false;
  mediaRecorder = null;

  updateButtonStates();
}

function updateButtonStates(): void {
  const startBtn = document.getElementById('startRecord') as HTMLButtonElement;
  const stopBtn = document.getElementById('stopRecord') as HTMLButtonElement;

  if (startBtn && stopBtn) {
    startBtn.disabled = isRecording;
    stopBtn.disabled = !isRecording;
  }
}

// ============================================================================
// MAIN LOOP
// ============================================================================

let lastFrameTime = performance.now();

function renderLoop(): void {
  const now = performance.now();
  const deltaTime = now - lastFrameTime;
  lastFrameTime = now;

  // Clear canvas
  ctx.fillStyle = '#000000';
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  // Draw video (mirrored horizontally for selfie effect)
  ctx.save();
  ctx.scale(-1, 1);
  ctx.drawImage(video, -canvas.width, 0, canvas.width, canvas.height);
  ctx.restore();

  // Detect hand
  let hasHand = false;
  if (handLandmarker && video.readyState >= 2) {
    const results: HandLandmarkerResult = handLandmarker.detectForVideo(video, now);

    if (results.landmarks && results.landmarks.length > 0) {
      hasHand = true;
      const landmarks = results.landmarks[0];

      // Mirror landmarks horizontally
      const mirroredLandmarks = landmarks.map(lm => ({
        x: 1 - lm.x,
        y: lm.y
      }));

      drawLandmarks(mirroredLandmarks);
    }
  }

  // Update state machine
  updateState(hasHand, now);

  // Draw HUD
  drawHUD();

  // Update and draw success animation
  if (state === 'success') {
    updateSuccessAnimation(deltaTime);
    drawSuccessAnimation();
  }

  // Update rotation animation
  rotationAngle += (deltaTime / 1000) * 2; // 2 rad/s

  animationFrameId = requestAnimationFrame(renderLoop);
}

// ============================================================================
// UI HELPERS
// ============================================================================

function updateStatusText(text: string): void {
  const statusEl = document.getElementById('status');
  if (statusEl) {
    statusEl.textContent = text;
  }
}

// ============================================================================
// INITIALIZATION
// ============================================================================

async function init(): Promise<void> {
  canvas = document.getElementById('canvas') as HTMLCanvasElement;
  ctx = canvas.getContext('2d')!;

  if (!ctx) {
    throw new Error('Could not get 2D context');
  }

  // Set initial canvas size
  canvas.width = WIDTH;
  canvas.height = HEIGHT;

  // Setup buttons
  const startBtn = document.getElementById('startRecord') as HTMLButtonElement;
  const stopBtn = document.getElementById('stopRecord') as HTMLButtonElement;

  startBtn?.addEventListener('click', startRecording);
  stopBtn?.addEventListener('click', stopRecording);

  try {
    // Initialize camera and MediaPipe
    await initCamera();
    await initHandLandmarker();

    // Start render loop
    renderLoop();

    updateStatusText('Ready - Place your hand in the frame');
  } catch (error) {
    console.error('Initialization error:', error);
    updateStatusText('❌ Initialization failed');
  }
}

// ============================================================================
// START APPLICATION
// ============================================================================

init();
