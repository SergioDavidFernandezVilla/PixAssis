type StreamFetchOptions = RequestInit;

export async function APIFetchStream(
  url: string,
  options: StreamFetchOptions = {}
): Promise<Response> {
  const res = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
    ...options,
  });

  if (!res.ok) {
    const error = await res.text();
    throw new Error(error || res.statusText);
  }

  return res;
}
