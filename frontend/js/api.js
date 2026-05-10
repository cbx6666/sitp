const API_BASE = `http://${window.location.hostname || "127.0.0.1"}:8000/api`;

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {})
    },
    ...options
  });

  if (!response.ok) {
    let message = `${response.status} ${response.statusText}`;
    try {
      const errorPayload = await response.json();
      message = errorPayload.detail || JSON.stringify(errorPayload);
    } catch (error) {
      // Ignore JSON parse errors and use the default status message.
    }
    throw new Error(message);
  }

  return response.json();
}

export async function calculate(algorithm, params) {
  return request("/calculate", {
    method: "POST",
    body: JSON.stringify({ algorithm, params })
  });
}

export async function compare(params) {
  return request("/compare", {
    method: "POST",
    body: JSON.stringify({ params })
  });
}

export async function getScenarios() {
  return request("/scenarios");
}

export async function getRoadConditions() {
  return request("/road-conditions");
}

export async function getTireTypes() {
  return request("/tire-types");
}

export async function getParamsSchema() {
  return request("/params/schema");
}

export async function batchTest(payload = {}) {
  return request("/batch-test", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}
