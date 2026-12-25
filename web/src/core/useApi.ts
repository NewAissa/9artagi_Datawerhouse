import { useEffect, useState } from "react";
import { useFilters } from "./filters";

interface ApiState<T> {
  data: T | null;
  err: string | null;
  loading: boolean;
}

/**
 * Fetch API data with global filters and optional endpoint parameters.
 * Correctly separates all query parameters.
 */
export function useApi<T>(
  path: string,
  extra = "",
  enabled = true,
) {
  const { qs } = useFilters();

  const [state, setState] = useState<ApiState<T>>({
    data: null,
    err: null,
    loading: true,
  });

  useEffect(() => {
    if (!enabled) return;

    let live = true;

    const buildUrl = () => {
      const [basePath, existingQuery = ""] = path.split("?");

      const params = new URLSearchParams(existingQuery);

      // Global filters: min_minutes, seasons, countries, ages.
      new URLSearchParams(qs).forEach((value, key) => {
        params.set(key, value);
      });

      // Additional endpoint filters: position, etc.
      const cleanExtra = extra.replace(/^[?&]+/, "");

      new URLSearchParams(cleanExtra).forEach((value, key) => {
        params.set(key, value);
      });

      const query = params.toString();

      return query ? `${basePath}?${query}` : basePath;
    };

    const url = buildUrl();

    setState((previous) => ({
      ...previous,
      loading: true,
      err: null,
    }));

    fetch(url)
      .then(async (response) => {
        if (!response.ok) {
          const body = await response.json().catch(() => ({}));

          throw new Error(
            body.detail ?? `API error ${response.status}`,
          );
        }

        return response.json();
      })
      .then((data: T) => {
        if (live) {
          setState({
            data,
            err: null,
            loading: false,
          });
        }
      })
      .catch((error: Error) => {
        if (live) {
          setState({
            data: null,
            err: error.message,
            loading: false,
          });
        }
      });

    return () => {
      live = false;
    };
  }, [path, qs, extra, enabled]);

  return state;
}