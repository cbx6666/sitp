import { createCanvasController } from "./canvas.js";
import { initUI } from "./ui.js";

async function bootstrap() {
  const canvas = document.getElementById("sceneCanvas");
  const controller = createCanvasController(canvas);
  await initUI(controller);
}

window.addEventListener("DOMContentLoaded", () => {
  bootstrap().catch((error) => {
    const message = document.getElementById("resultMessage");
    if (message) {
      message.textContent = `初始化失败：${error.message}`;
      message.className = "result-message error";
    }
    console.error(error);
  });
});
