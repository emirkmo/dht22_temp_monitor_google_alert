# Home Assistant quick start

[Deploy the API](../README.md#deploy-for-home-assistant) and check that
Home Assistant can reach `http://oak.local:8000/latest`. Replace the example
hostname with one that resolves from Home Assistant. A single
[REST resource](https://www.home-assistant.io/integrations/rest/) supplies both
measurements every 30 seconds.

Add the example below to `configuration.yaml`. If you already have a `rest:`
list, append just the resource to it. Keep site-specific settings private.

```yaml
rest:
  - resource: http://oak.local:8000/latest
    scan_interval: 30
    timeout: 5
    sensor:
      - name: Oak Temperature
        unique_id: oak_temperature
        device_class: temperature
        state_class: measurement
        unit_of_measurement: "°C"
        value_template: "{{ value_json.temperature }}"
        availability: >-
          {{ is_number(value_json.temperature) and
             -30 <= as_timestamp(now()) - as_timestamp(value_json.timestamp, 0) <= 120 }}
      - name: Oak Humidity
        unique_id: oak_humidity
        device_class: humidity
        state_class: measurement
        unit_of_measurement: "%"
        value_template: "{{ value_json.humidity }}"
        availability: >-
          {{ is_number(value_json.humidity) and
             -30 <= as_timestamp(now()) - as_timestamp(value_json.timestamp, 0) <= 120 }}
```

Check the configuration, then restart Home Assistant for the first setup.
Verify both values in Developer Tools → States. Assign the entities to a room
and add them to Home favorites or a dashboard. Recorder builds history from
the polls. Older SQLite samples stay on the Pi.

Use distinct names and unique IDs for each Pi. When a device moves, update
its area and display names. Keep the IDs stable so its history follows it.
