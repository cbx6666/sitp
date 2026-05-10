const ROAD_HALF_HEIGHT = 42;
const CAR_WIDTH = 78;
const CAR_HEIGHT = 34;
const CAR_X = 160;
const PIXELS_PER_METER = 8;
const LANE_DASH_LENGTH = 72;
const LANE_DASH_GAP = 56;
const ROADSIDE_MARKER_SPACING = 120;

function cloneData(value) {
  return JSON.parse(JSON.stringify(value));
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function stateLabel(state, paused) {
  if (paused && (state === "RUNNING" || state === "BRAKING")) {
    return "PAUSED";
  }
  return state;
}

class BrakingCanvasController {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.roadConditions = {};
    this.listeners = [];
    this.params = null;
    this.result = null;
    this.state = "IDLE";
    this.paused = false;
    this.positionM = 0;
    this.speedMs = 0;
    this.reactionRemaining = 0;
    this.deceleration = 0;
    this.lastTimestamp = 0;
    this.feedbackPulse = 0;

    requestAnimationFrame((timestamp) => this.frame(timestamp));
  }

  setReferenceData({ roadConditions }) {
    this.roadConditions = roadConditions || {};
  }

  subscribe(listener) {
    this.listeners.push(listener);
    listener(this.getTelemetry());
  }

  updateScenario(params, result) {
    this.params = cloneData(params);
    this.result = cloneData(result);

    if (["IDLE", "STOPPED", "COLLISION"].includes(this.state)) {
      this.reset();
    }
  }

  start() {
    if (!this.params || !this.result) {
      return;
    }

    if (["STOPPED", "COLLISION"].includes(this.state)) {
      this.reset();
    }

    this.paused = false;
    if (this.state === "IDLE") {
      this.state = "RUNNING";
    }
  }

  togglePause() {
    if (this.state === "RUNNING" || this.state === "BRAKING") {
      this.paused = !this.paused;
    }
    return this.paused;
  }

  reset() {
    if (!this.params || !this.result) {
      this.state = "IDLE";
      this.paused = false;
      this.positionM = 0;
      this.speedMs = 0;
      this.reactionRemaining = 0;
      this.deceleration = 0;
      return;
    }

    this.state = "IDLE";
    this.paused = false;
    this.positionM = 0;
    this.speedMs = this.params.velocity / 3.6;
    this.reactionRemaining = this.speedMs > 0 ? this.result.reaction_distance / this.speedMs : 0;
    this.deceleration = this.result.deceleration;
    this.feedbackPulse = 0;
  }

  getTelemetry() {
    const obstacleDistance = this.params ? this.params.obstacle_distance : 0;
    return {
      state: stateLabel(this.state, this.paused),
      paused: this.paused,
      speedKmh: this.speedMs * 3.6,
      distanceToObstacle: Math.max(obstacleDistance - this.positionM, 0),
      travelledDistance: this.positionM,
      collision: this.state === "COLLISION",
      safeBrakingDistance: this.result ? this.result.safe_braking_distance : 0,
      brakingDistance: this.result ? this.result.braking_distance : 0,
      reactionDistance: this.result ? this.result.reaction_distance : 0,
      deceleration: this.result ? this.result.deceleration : 0,
      riskLevel: this.result ? this.result.risk_level : "safe"
    };
  }

  emit() {
    const telemetry = this.getTelemetry();
    this.listeners.forEach((listener) => listener(telemetry));
  }

  frame(timestamp) {
    const dt = this.lastTimestamp ? Math.min((timestamp - this.lastTimestamp) / 1000, 0.05) : 0;
    this.lastTimestamp = timestamp;
    this.update(dt);
    this.draw(timestamp);
    this.emit();
    requestAnimationFrame((nextTimestamp) => this.frame(nextTimestamp));
  }

  update(dt) {
    if (!this.params || !this.result || this.paused || dt <= 0) {
      return;
    }

    if (this.state === "RUNNING") {
      this.positionM += this.speedMs * dt;
      this.reactionRemaining -= dt;
      if (this.remainingDistance() <= 0) {
        this.state = "COLLISION";
      } else if (this.reactionRemaining <= 0) {
        this.state = "BRAKING";
      }
      return;
    }

    if (this.state === "BRAKING") {
      const speedBefore = this.speedMs;
      this.speedMs = Math.max(0, this.speedMs - this.deceleration * dt);
      this.positionM += ((speedBefore + this.speedMs) / 2) * dt;

      if (this.remainingDistance() <= 0 && this.speedMs > 0.5) {
        this.state = "COLLISION";
      } else if (this.speedMs <= 0.01) {
        this.speedMs = 0;
        this.state = "STOPPED";
      }
    }
  }

  remainingDistance() {
    return (this.params?.obstacle_distance || 0) - this.positionM;
  }

  worldOffsetPx() {
    return this.positionM * PIXELS_PER_METER;
  }

  roadLine() {
    const leftY = 285;
    const rightY = leftY - clamp(this.params?.slope || 0, -30, 30) * 2.4;
    return { leftY, rightY };
  }

  roadYAt(x) {
    const { leftY, rightY } = this.roadLine();
    const ratio = clamp(x, 0, this.canvas.width) / this.canvas.width;
    return leftY + (rightY - leftY) * ratio;
  }

  roadColor() {
    const roadKey = this.params?.road_condition;
    return this.roadConditions?.[roadKey]?.color || "#5b6470";
  }

  draw(timestamp) {
    const { ctx, canvas } = this;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    this.drawBackground();
    this.drawRoad();
    this.drawScale();
    this.drawPreviewLine();
    this.drawObstacle();
    this.drawCar();
    this.drawFeedback(timestamp);
  }

  drawBackground() {
    const { ctx, canvas } = this;
    const sky = ctx.createLinearGradient(0, 0, 0, canvas.height);
    sky.addColorStop(0, "#10243c");
    sky.addColorStop(0.55, "#17304d");
    sky.addColorStop(1, "#0c1523");
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    ctx.fillStyle = "rgba(255,255,255,0.04)";
    for (let i = 0; i < 6; i += 1) {
      ctx.beginPath();
      ctx.arc(120 + i * 190, 70 + (i % 2) * 24, 24 + (i % 3) * 14, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  drawRoad() {
    const { ctx, canvas } = this;
    const { leftY, rightY } = this.roadLine();
    const color = this.roadColor();

    ctx.beginPath();
    ctx.moveTo(0, leftY - ROAD_HALF_HEIGHT);
    ctx.lineTo(canvas.width, rightY - ROAD_HALF_HEIGHT);
    ctx.lineTo(canvas.width, rightY + ROAD_HALF_HEIGHT);
    ctx.lineTo(0, leftY + ROAD_HALF_HEIGHT);
    ctx.closePath();
    ctx.fillStyle = color;
    ctx.fill();

    ctx.strokeStyle = "rgba(255,255,255,0.75)";
    ctx.lineWidth = 4;
    this.drawLaneMarkers();
    this.drawRoadsideMarkers();
  }

  drawLaneMarkers() {
    const { ctx, canvas } = this;
    const cycle = LANE_DASH_LENGTH + LANE_DASH_GAP;
    const offset = this.worldOffsetPx() % cycle;

    ctx.save();
    ctx.strokeStyle = "rgba(255,255,255,0.82)";
    ctx.lineWidth = 4;
    ctx.lineCap = "round";

    for (let startX = -offset; startX < canvas.width + cycle; startX += cycle) {
      const x1 = clamp(startX, 0, canvas.width);
      const x2 = clamp(startX + LANE_DASH_LENGTH, 0, canvas.width);
      if (x2 <= 0 || x1 >= canvas.width || x2 <= x1) {
        continue;
      }

      ctx.beginPath();
      ctx.moveTo(x1, this.roadYAt(x1));
      ctx.lineTo(x2, this.roadYAt(x2));
      ctx.stroke();
    }

    ctx.restore();
  }

  drawRoadsideMarkers() {
    const { ctx, canvas } = this;
    const offset = this.worldOffsetPx() % ROADSIDE_MARKER_SPACING;

    ctx.save();
    ctx.lineWidth = 3;

    for (
      let markerX = -offset;
      markerX < canvas.width + ROADSIDE_MARKER_SPACING;
      markerX += ROADSIDE_MARKER_SPACING
    ) {
      const x = clamp(markerX, -20, canvas.width + 20);
      const roadCenterY = this.roadYAt(x);

      ctx.strokeStyle = "rgba(148, 163, 184, 0.65)";
      ctx.beginPath();
      ctx.moveTo(x, roadCenterY - ROAD_HALF_HEIGHT - 8);
      ctx.lineTo(x, roadCenterY - ROAD_HALF_HEIGHT - 24);
      ctx.stroke();

      ctx.strokeStyle = "rgba(45, 212, 191, 0.6)";
      ctx.beginPath();
      ctx.moveTo(x, roadCenterY + ROAD_HALF_HEIGHT + 8);
      ctx.lineTo(x, roadCenterY + ROAD_HALF_HEIGHT + 18);
      ctx.stroke();
    }

    ctx.restore();
  }

  drawScale() {
    const { ctx, canvas } = this;
    const baseY = canvas.height - 34;

    ctx.strokeStyle = "rgba(156,178,201,0.35)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(0, baseY);
    ctx.lineTo(canvas.width, baseY);
    ctx.stroke();

    for (let meters = 0; meters <= 120; meters += 10) {
      const x = CAR_X + meters * PIXELS_PER_METER;
      if (x > canvas.width - 20) {
        break;
      }
      ctx.beginPath();
      ctx.moveTo(x, baseY - 8);
      ctx.lineTo(x, baseY + 8);
      ctx.stroke();
      ctx.fillStyle = "#a5bdd6";
      ctx.font = "14px Segoe UI";
      ctx.fillText(`${meters}m`, x - 14, baseY + 26);
    }
  }

  drawPreviewLine() {
    if (!this.result) {
      return;
    }

    const { ctx, canvas } = this;
    const lineLength = this.result.safe_braking_distance * PIXELS_PER_METER;
    const roadY = this.roadYAt(CAR_X);
    const previewX = clamp(CAR_X + lineLength, CAR_X + 24, canvas.width - 28);
    const riskColor = this.result.collision ? "#fb7185" : "#22c55e";

    ctx.save();
    ctx.strokeStyle = riskColor;
    ctx.lineWidth = 3;
    ctx.setLineDash([10, 8]);
    ctx.beginPath();
    ctx.moveTo(CAR_X + CAR_WIDTH * 0.5, roadY - 32);
    ctx.lineTo(previewX, roadY - 32);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = riskColor;
    ctx.fillRect(previewX - 3, roadY - 40, 6, 18);
    ctx.restore();
  }

  drawObstacle() {
    if (!this.params) {
      return;
    }

    const { ctx } = this;
    const obstacleX = CAR_X + this.remainingDistance() * PIXELS_PER_METER;
    const y = this.roadYAt(obstacleX) - 48;

    ctx.fillStyle = "#f97316";
    ctx.fillRect(obstacleX - 18, y, 36, 44);
    ctx.fillStyle = "#fff7ed";
    ctx.font = "bold 16px Segoe UI";
    ctx.fillText("!", obstacleX - 4, y + 28);
  }

  drawCar() {
    const { ctx } = this;
    const bodyColor =
      this.state === "BRAKING" || this.state === "COLLISION" ? "#ef4444" : "#38bdf8";
    const y = this.roadYAt(CAR_X) - CAR_HEIGHT - 8;

    ctx.fillStyle = "rgba(0,0,0,0.18)";
    ctx.fillRect(CAR_X - 8, y + 24, CAR_WIDTH + 16, CAR_HEIGHT + 18);

    ctx.fillStyle = bodyColor;
    ctx.fillRect(CAR_X, y, CAR_WIDTH, CAR_HEIGHT);
    ctx.fillStyle = "#bae6fd";
    ctx.fillRect(CAR_X + 12, y + 6, 22, 12);
    ctx.fillRect(CAR_X + 42, y + 6, 22, 12);

    ctx.fillStyle = "#0f172a";
    ctx.fillRect(CAR_X + 8, y + CAR_HEIGHT - 4, 18, 8);
    ctx.fillRect(CAR_X + 52, y + CAR_HEIGHT - 4, 18, 8);

    if (this.state === "BRAKING") {
      ctx.fillStyle = "#fecaca";
      ctx.fillRect(CAR_X + CAR_WIDTH - 6, y + 8, 5, 6);
      ctx.fillRect(CAR_X + CAR_WIDTH - 6, y + 20, 5, 6);
    }
  }

  drawFeedback(timestamp) {
    const { ctx, canvas } = this;

    if (this.state === "STOPPED") {
      ctx.fillStyle = "rgba(34,197,94,0.14)";
      ctx.fillRect(16, 16, 220, 56);
      ctx.strokeStyle = "rgba(34,197,94,0.55)";
      ctx.strokeRect(16, 16, 220, 56);
      ctx.fillStyle = "#bbf7d0";
      ctx.font = "bold 24px Segoe UI";
      ctx.fillText("安全停止", 34, 52);
    }

    if (this.state === "COLLISION") {
      const flash = 0.18 + ((Math.sin(timestamp / 120) + 1) / 2) * 0.22;
      ctx.fillStyle = `rgba(251, 113, 133, ${flash})`;
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = "#ffe4e6";
      ctx.font = "bold 30px Segoe UI";
      ctx.fillText("发生碰撞", 36, 58);
    }
  }
}

export function createCanvasController(canvasElement) {
  return new BrakingCanvasController(canvasElement);
}
