# Operational Technology (OT) Security Policy

| Field | Value |
|---|---|
| Document ID | ISP-010 |
| Version | 2.0 |
| Owner | Head of Production Engineering |
| Co-owner | CISO |
| Effective | 1 February 2025 |
| Review cycle | Annual |
| Classification | Internal |

> Fictional company — synthetic test data. Based on IEC 62443.

## 1. Purpose

This policy protects the production systems of the Näfels plant — furnaces, sintering lines, coating systems, cleanroom equipment, process control systems and the quality laboratory — against cyber threats that could cause production stoppages, quality defects, safety hazards or theft of process recipes.

## 2. Scope

2.1 All industrial control systems (ICS), programmable logic controllers (PLCs), SCADA and human-machine interfaces (HMIs), the historian, engineering workstations and the production network.

2.2 All persons working on OT systems, including staff of Fabrikon Services GmbH and equipment vendors.

## 3. Safety first

3.1 Safety of people and equipment takes priority over all other security objectives.

3.2 Security measures must not be applied to OT systems without testing and approval by Production Engineering, as they may affect safe operation.

## 4. Network architecture

4.1 The production network is divided into zones and conduits in line with IEC 62443-3-2.

4.2 The production network is separated from the office network by an industrial demilitarised zone (IDMZ). There is no direct connection between OT systems and the internet.

4.3 Data exchange between the office network and OT (e.g. production orders, historian data) takes place only through defined services in the IDMZ.

4.4 Wireless networks in production zones are permitted only for approved use cases and must be isolated from control networks.

## 5. Asset management and patching

5.1 Production Engineering maintains an inventory of all OT assets, including firmware versions.

5.2 Security patches for OT systems are assessed within 30 days of publication and installed during planned maintenance windows after testing. Where patching is not possible, compensating controls are documented.

5.3 OT systems are monitored by a passive industrial security monitoring system, which sends alerts to the SIEM.

## 6. Remote access to OT

6.1 Remote access to OT systems is permitted only through the OT jump host in the IDMZ, with MFA.

6.2 Vendor remote maintenance must be requested at least 24 hours in advance, except in emergencies approved by the shift manager. The connection is enabled only for the maintenance window and the session is recorded.

6.3 Permanent remote connections by vendors (e.g. vendor-installed modems or remote access boxes) are prohibited.

## 7. Removable media and maintenance laptops

7.1 USB storage devices may be connected to OT systems only after being scanned at the malware scanning kiosk at the plant entrance.

7.2 Maintenance laptops of Fabrikon Services GmbH and equipment vendors must be registered with Production Engineering, have current endpoint protection, and be scanned at the kiosk before each use. Unregistered laptops must not be connected to the production network.

## 8. Recipes and process data

8.1 Material formulas and process recipes are classified Restricted (see ISP-005) and are stored only in the recipe management system.

8.2 Copying recipes to removable media or to the office network requires approval by the Head of Production Engineering.

## 9. Backup and recovery

9.1 PLC programs, HMI projects and configurations are backed up after every change and at least monthly.

9.2 Offline backups are stored in a fire-proof safe. Recovery is tested at least annually.

## 10. OT incidents

Suspected OT incidents are reported immediately to the shift manager and the Service Desk and are handled as Critical in line with ISP-007.
