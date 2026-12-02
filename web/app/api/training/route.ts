import { NextResponse } from "next/server";
import { callService, serviceUrl } from "@/lib/services";

// GET /api/training: status of the local MLX LoRA smoke test, read from the internal `local_train` service.
export async function GET() {
  if (!serviceUrl("LOCAL_TRAIN_URL", "status")) {
    return NextResponse.json({ error: "local_train service is not bound (run `vercel dev`)" }, { status: 503 });
  }
  try {
    return NextResponse.json(await callService("LOCAL_TRAIN_URL", "status"));
  } catch (err) {
    console.error("[api/training]", err);
    return NextResponse.json({ error: "local_train service unavailable" }, { status: 502 });
  }
}
