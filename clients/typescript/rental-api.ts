// Generated from docs/openapi.json by scripts/gen_openapi.py. Do not edit by hand.
// Frappe Rental API 1.0.0

export class RentalApiError extends Error {
  constructor(public status: number, public body: unknown) {
    super(`Rental API answered ${status}`)
  }
}

export type AvailabilityResult = Array<{
  rental_unit: string;
  unit_name?: string | null;
  rental_item: string;
  item_name?: string | null;
  rental_type: string;
  location?: string | null;
  free_qty?: number | null;
  price?: number | null;
  currency?: string | null;
}>
export interface AvailabilityArgs {
  from_datetime: string;
  to_datetime: string;
  rental_type?: string;
  rental_item?: string;
  qty?: number;
  location?: string;
  limit?: number;
}

export type BookingResult = {
  name: string;
  customer: string;
  status: string;
  rental_type: string;
  from_datetime: string;
  to_datetime: string;
  grand_total: number;
  currency: string;
  hold_expires_on?: string | null;
  lines: Array<{
    rental_item: string;
    rental_unit?: string | null;
    qty?: number | null;
  }>;
}
export interface BookingArgs {
  name: string;
}

export type BookingsResult = {
  bookings: Array<{
    name: string;
    customer: string;
    status: string;
    rental_type: string;
    from_datetime: string;
    to_datetime: string;
    grand_total: number;
    currency: string;
    hold_expires_on?: string | null;
  }>;
  more: boolean;
}
export interface BookingsArgs {
  status?: string;
  customer?: string;
  start?: number;
  page_length?: number;
}

export type CatalogueResult = {
  items: Array<{
    name: string;
    item_name: string;
    rental_type: string;
    location?: string | null;
    capacity_people?: number | null;
    price?: number | null;
    currency?: string | null;
  }>;
  more?: boolean | null;
}
export interface CatalogueArgs {
  rental_type?: string;
  location?: string;
  qty?: number;
  from_datetime?: string;
  to_datetime?: string;
  start?: number;
}

export type CreateBookingResult = {
  name: string;
  status: string;
  hold_expires_on?: string | null;
}
export interface CreateBookingArgs {
  customer: string;
  rental_type: string;
  from_datetime: string;
  to_datetime: string;
  items: Array<{
    rental_item: string;
    qty?: number | null;
  }>;
  hold?: number;
  idempotencyKey?: string;
}

export type UsageResult = {
  key: string;
  usage: {
    day: string;
    calls: number;
    denied: number;
  }[];
}
export interface UsageArgs {
  days?: number;
}

export type OpenapiSpecResult = Record<string, unknown>

export class RentalApi {
  constructor(private baseUrl: string, private apiKey?: string, private fetchImpl: typeof fetch = fetch) {}

  private async call<T>(verb: 'GET' | 'POST', method: string, args: Record<string, unknown>): Promise<T> {
    const url = new URL(`${this.baseUrl.replace(/\/$/, '')}/api/method/frappe_rental.api.v1.${method}`)
    const headers: Record<string, string> = { Accept: 'application/json' }
    if (this.apiKey) headers['X-Rental-Api-Key'] = this.apiKey
    const { idempotencyKey, ...rest } = args as Record<string, unknown> & { idempotencyKey?: string }
    if (idempotencyKey) headers['Idempotency-Key'] = idempotencyKey
    let body: string | undefined
    if (verb === 'GET') {
      for (const [k, v] of Object.entries(rest)) if (v !== undefined && v !== null) url.searchParams.set(k, String(v))
    } else {
      headers['Content-Type'] = 'application/json'
      body = JSON.stringify(rest)
    }
    const res = await this.fetchImpl(url.toString(), { method: verb, headers, body })
    const json = await res.json().catch(() => null)
    if (!res.ok) throw new RentalApiError(res.status, json)
    return (json as { message: T }).message
  }

  /** Free units for a period, cheapest first, with the price per item. (scope: availability:read) */
  availability(args: AvailabilityArgs): Promise<AvailabilityResult> {
    return this.call('GET', 'availability', args)
  }

  /** One booking with its lines. (scope: bookings:read) */
  booking(args: BookingArgs): Promise<BookingResult> {
    return this.call('GET', 'booking', args)
  }

  /** List bookings the key's user may read, newest first. (scope: bookings:read) */
  bookings(args: BookingsArgs = {}): Promise<BookingsResult> {
    return this.call('GET', 'bookings', args)
  }

  /** List published items. With dates, only items with a free unit and their price for the period. (scope: catalogue:read) */
  catalogue(args: CatalogueArgs = {}): Promise<CatalogueResult> {
    return this.call('GET', 'catalogue', args)
  }

  /** Create a draft booking, or a held one with ``hold=1``. Send an ``Idempotency-Key`` header to make retries safe. (scope: bookings:write) */
  create_booking(args: CreateBookingArgs): Promise<CreateBookingResult> {
    return this.call('POST', 'create_booking', args)
  }

  /** Your own call counts per day for this key. (scope: any valid key) */
  usage(args: UsageArgs = {}): Promise<UsageResult> {
    return this.call('GET', 'usage', args)
  }

  /** This document (scope: any valid key) */
  openapi_spec(): Promise<OpenapiSpecResult> {
    return this.call('GET', 'openapi_spec', {})
  }
}
