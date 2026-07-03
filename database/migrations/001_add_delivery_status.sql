alter table shipments add column if not exists delivery_status text
  check (delivery_status in ('delivered', 'returned_refused'));
