import {
  batchTest,
  calculate,
  getParamsSchema,
  getRoadConditions,
  getScenarios,
  getTireTypes
} from "./api.js";

const rangeFormatters = {
  velocityInput: (value) => `${Number(value).toFixed(0)} km/h`,
  slopeInput: (value) => `${Number(value).toFixed(1)}%`,
  tireWearInput: (value) => `${Number(value).toFixed(0)}%`,
  reactionTimeInput: (value) => `${Number(value).toFixed(2)} s`,
  loadInput: (value) => `${Number(value).toFixed(0)} kg`,
  temperatureInput: (value) => `${Number(value).toFixed(0)}°C`,
  visibilityInput: (value) => `${Number(value).toFixed(0)} m`,
  obstacleDistanceInput: (value) => `${Number(value).toFixed(0)} m`,
  safetyMarginInput: (value) => `${Number(value).toFixed(1)} m`
};

const labelTargets = {
  velocityInput: "velocityValue",
  slopeInput: "slopeValue",
  tireWearInput: "tireWearValue",
  reactionTimeInput: "reactionTimeValue",
  loadInput: "loadValue",
  temperatureInput: "temperatureValue",
  visibilityInput: "visibilityValue",
  obstacleDistanceInput: "obstacleDistanceValue",
  safetyMarginInput: "safetyMarginValue"
};

function el(id) {
  return document.getElementById(id);
}

function setMessage(text, tone = "") {
  const node = el("resultMessage");
  node.textContent = text;
  node.className = `result-message ${tone}`.trim();
}

function debounce(fn, delay = 160) {
  let timer = null;
  return (...args) => {
    clearTimeout(timer);
    timer = window.setTimeout(() => fn(...args), delay);
  };
}

function updateRangeBadges() {
  Object.entries(labelTargets).forEach(([inputId, valueId]) => {
    const input = el(inputId);
    if (!input) {
      return;
    }
    const formatter = rangeFormatters[inputId] || ((value) => value);
    el(valueId).textContent = formatter(input.value);
  });
}

function populateSelect(select, options) {
  select.innerHTML = options
    .map((option) => `<option value="${option.value}">${option.label}</option>`)
    .join("");
}

function collectParams() {
  return {
    velocity: Number(el("velocityInput").value),
    road_condition: el("roadConditionSelect").value,
    slope: Number(el("slopeInput").value),
    tire_type: el("tireTypeSelect").value,
    tire_wear: Number(el("tireWearInput").value),
    reaction_time: Number(el("reactionTimeInput").value),
    mass: Number(el("massInput").value),
    load: Number(el("loadInput").value),
    has_abs: el("absInput").checked,
    weather: el("weatherSelect").value,
    temperature: Number(el("temperatureInput").value),
    visibility: Number(el("visibilityInput").value),
    obstacle_distance: Number(el("obstacleDistanceInput").value),
    safety_margin: Number(el("safetyMarginInput").value)
  };
}

function fillForm(params) {
  el("velocityInput").value = params.velocity;
  el("roadConditionSelect").value = params.road_condition;
  el("slopeInput").value = params.slope;
  el("tireTypeSelect").value = params.tire_type;
  el("tireWearInput").value = params.tire_wear;
  el("reactionTimeInput").value = params.reaction_time;
  el("massInput").value = params.mass;
  el("loadInput").value = params.load;
  el("absInput").checked = Boolean(params.has_abs);
  el("weatherSelect").value = params.weather;
  el("temperatureInput").value = params.temperature;
  el("visibilityInput").value = params.visibility;
  el("obstacleDistanceInput").value = params.obstacle_distance;
  el("safetyMarginInput").value = params.safety_margin;
  updateRangeBadges();
}

function updateMetrics(result) {
  if (!result) {
    return;
  }
  el("metricSafeDistance").textContent = `${result.safe_braking_distance.toFixed(2)} m`;
  el("metricBrakeDistance").textContent = `${result.braking_distance.toFixed(2)} m`;
  el("metricReactionDistance").textContent = `${result.reaction_distance.toFixed(2)} m`;
  el("metricDeceleration").textContent = `${result.deceleration.toFixed(2)} m/s²`;
  el("metricRisk").textContent = result.risk_level;
  el("metricRisk").className = `risk-${result.risk_level}`;
}

function updateTelemetry(telemetry) {
  el("metricState").textContent = telemetry.state;
  el("metricSpeed").textContent = `${telemetry.speedKmh.toFixed(1)} km/h`;
  el("metricObstacle").textContent = `${telemetry.distanceToObstacle.toFixed(2)} m`;
  el("sceneStateBadge").textContent = telemetry.state;
}

function renderScenarioButtons(scenarios, onSelect) {
  const container = el("scenarioButtons");
  container.innerHTML = "";

  scenarios.forEach((scenario, index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = scenario.name_zh;
    button.addEventListener("click", () => {
      Array.from(container.children).forEach((child) => child.classList.remove("active"));
      button.classList.add("active");
      onSelect(scenario);
    });
    if (index === 0) {
      button.classList.add("active");
    }
    container.appendChild(button);
  });
}

function renderBatchTable(payload) {
  const table = el("batchResultsTable");
  const body = el("batchResultsBody");
  const algorithms = payload.algorithms;

  table.querySelector("thead").innerHTML = `
    <tr>
      <th>场景</th>
      ${algorithms.map((algorithm) => `<th>${algorithm}</th>`).join("")}
      <th>风险</th>
    </tr>
  `;

  body.innerHTML = payload.rows
    .map((row) => {
      const risk = algorithms
        .map((name) => row.results[name]?.risk_level || "safe")
        .sort((left, right) => {
          const order = { safe: 0, warning: 1, danger: 2, collision: 3 };
          return order[right] - order[left];
        })[0];

      const columns = algorithms
        .map((name) => {
          const value = row.results[name];
          return `<td>${value.safe_braking_distance.toFixed(2)} m</td>`;
        })
        .join("");

      return `
        <tr>
          <td>
            <strong>${row.name}</strong><br />
            <span class="table-meta">${row.description}</span>
          </td>
          ${columns}
          <td class="risk-${risk}">${risk}</td>
        </tr>
      `;
    })
    .join("");
}

function exportJson(currentAlgorithm, currentParams, currentResult) {
  const payload = {
    algorithm: currentAlgorithm,
    params: currentParams,
    result: currentResult,
    exported_at: new Date().toISOString()
  };
  const blob = new Blob([JSON.stringify(payload, null, 2)], {
    type: "application/json"
  });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "autodrive-braking-result.json";
  anchor.click();
  URL.revokeObjectURL(url);
}

export async function initUI(canvasController) {
  const [schema, roadConditions, tireTypes, scenariosResponse] = await Promise.all([
    getParamsSchema(),
    getRoadConditions(),
    getTireTypes(),
    getScenarios()
  ]);

  const scenarios = scenariosResponse.items;
  const algorithms = schema.algorithms;

  canvasController.setReferenceData({
    roadConditions: roadConditions.items,
    tireTypes: tireTypes.items
  });

  populateSelect(
    el("algorithmSelect"),
    algorithms.map((name) => ({ value: name, label: name }))
  );
  populateSelect(el("roadConditionSelect"), schema.options.road_condition);
  populateSelect(el("tireTypeSelect"), schema.options.tire_type);
  populateSelect(el("weatherSelect"), schema.options.weather);

  const defaults = scenarios[0]?.params || schema.defaults;
  fillForm(defaults);

  let currentAlgorithm = el("algorithmSelect").value || algorithms[0];
  let currentParams = collectParams();
  let currentResult = null;

  renderScenarioButtons(scenarios, async (scenario) => {
    fillForm(scenario.params);
    await refreshResult(true);
    setMessage(`已加载场景：${scenario.name_zh}`, "success");
  });

  canvasController.subscribe((telemetry) => {
    updateTelemetry(telemetry);
  });

  async function refreshResult(showSuccessMessage = false) {
    try {
      currentAlgorithm = el("algorithmSelect").value;
      currentParams = collectParams();
      const response = await calculate(currentAlgorithm, currentParams);
      currentParams = response.params;
      currentResult = response.result;
      updateMetrics(currentResult);
      canvasController.updateScenario(currentParams, currentResult);
      if (showSuccessMessage) {
        setMessage(
          `${currentAlgorithm} 已更新，安全制动距离 ${currentResult.safe_braking_distance.toFixed(2)} m`,
          "success"
        );
      }
    } catch (error) {
      setMessage(`计算失败：${error.message}`, "error");
    }
  }

  const debouncedRefresh = debounce(() => refreshResult(false), 140);

  [
    "velocityInput",
    "roadConditionSelect",
    "slopeInput",
    "tireTypeSelect",
    "tireWearInput",
    "reactionTimeInput",
    "massInput",
    "loadInput",
    "absInput",
    "weatherSelect",
    "temperatureInput",
    "visibilityInput",
    "obstacleDistanceInput",
    "safetyMarginInput",
    "algorithmSelect"
  ].forEach((id) => {
    const node = el(id);
    const eventName = node.type === "range" ? "input" : "change";
    node.addEventListener(eventName, () => {
      updateRangeBadges();
      debouncedRefresh();
    });
  });

  el("massInput").addEventListener("input", debouncedRefresh);

  el("startButton").addEventListener("click", async () => {
    if (!currentResult) {
      await refreshResult(false);
    }
    canvasController.start();
    el("pauseButton").textContent = "暂停";
    setMessage("动画已开始。", "success");
  });

  el("pauseButton").addEventListener("click", () => {
    const paused = canvasController.togglePause();
    el("pauseButton").textContent = paused ? "继续" : "暂停";
    setMessage(paused ? "动画已暂停。" : "动画继续运行。");
  });

  el("resetButton").addEventListener("click", () => {
    canvasController.reset();
    el("pauseButton").textContent = "暂停";
    setMessage("动画已重置。");
  });

  el("compareButton").addEventListener("click", async () => {
    try {
      setMessage("正在执行批量测试…");
      const payload = await batchTest({
        algorithms,
        scenarios: scenarios.map((scenario) => scenario.key)
      });
      renderBatchTable(payload);
      setMessage("批量测试完成。", "success");
    } catch (error) {
      setMessage(`批量测试失败：${error.message}`, "error");
    }
  });

  el("exportButton").addEventListener("click", () => {
    if (!currentResult) {
      setMessage("当前还没有可导出的结果。", "error");
      return;
    }
    exportJson(currentAlgorithm, currentParams, currentResult);
    setMessage("结果已导出为 JSON。", "success");
  });

  await refreshResult(true);
}
