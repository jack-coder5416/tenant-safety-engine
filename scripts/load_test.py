import argparse
import asyncio
import time

import httpx


async def run_request(client: httpx.AsyncClient, url: str, api_key: str) -> tuple[int, float]:
    started = time.perf_counter()
    response = await client.post(
        url,
        headers={"X-API-Key": api_key, "X-Correlation-ID": f"load-{time.time_ns()}"},
        json={"prompt": "A benign security-testing request"},
    )
    return response.status_code, (time.perf_counter() - started) * 1000


async def run_load(
    url: str,
    api_key: str,
    concurrency: int,
    duration_seconds: float,
) -> None:
    async with httpx.AsyncClient(timeout=30.0, limits=httpx.Limits(max_connections=concurrency)) as client:
        async def worker() -> None:
            while True:
                await run_request(client, url, api_key)

        tasks = [asyncio.create_task(worker()) for _ in range(concurrency)]
        await asyncio.sleep(duration_seconds)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def main() -> None:
    parser = argparse.ArgumentParser(description="Exercise the safety inference endpoint")
    parser.add_argument("--url", required=True)
    parser.add_argument("--api-key", required=True)
    parser.add_argument("--concurrency", type=int, default=5)
    parser.add_argument("--duration", type=float, default=30.0)
    args = parser.parse_args()
    if args.concurrency < 1 or args.duration <= 0:
        parser.error("concurrency must be positive and duration must be greater than zero")
    await run_load(args.url, args.api_key, args.concurrency, args.duration)


if __name__ == "__main__":
    asyncio.run(main())
