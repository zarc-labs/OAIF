"""Binding slices exercised through each technology's own SDK, not an OAIF codec.

Missing SDKs fail the campaign; nothing here skips.
"""
import unittest
from tools import native
from oaif.contract import ROOT, load, InvalidContract

DOC = load(ROOT / "examples/bindings/observation.yaml")
VALUES = ("0", "1", "305419896", "4294967295")
EXCHANGED = ("0", "4294967295")


class NativeStackBindings(unittest.TestCase):
    def p(self, profile):
        return native.plan(DOC, "count", profile)

    def test_native_parquet_column(self):
        p = self.p("parquet_column_u32")
        for v in VALUES:
            self.assertEqual(native.parquet_column_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.parquet_column_u32(DOC, p, "4294967296")

    def test_native_mdf_channel(self):
        p = self.p("mdf_channel_u32")
        for v in VALUES:
            self.assertEqual(native.mdf_channel_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.mdf_channel_u32(DOC, p, "-1")

    def test_native_graphql_scalar(self):
        p = self.p("graphql_scalar_u32")
        for v in VALUES:
            self.assertEqual(native.graphql_scalar_u32(DOC, p, v)["value"], v)

    def test_native_grpc_unary_loopback(self):
        p = self.p("grpc_unary_u32")
        for v in EXCHANGED:
            with self.subTest(v=v):
                self.assertEqual(native.grpc_unary_u32(DOC, p, v)["value"], v)

    def test_native_zenoh_keyexpr_loopback(self):
        p = self.p("zenoh_keyexpr_u32")
        for v in EXCHANGED:
            with self.subTest(v=v):
                self.assertEqual(native.zenoh_keyexpr_u32(DOC, p, v)["value"], v)

    def test_native_dds_sample_loopback(self):
        p = self.p("dds_rtps_u32")
        for v in EXCHANGED:
            with self.subTest(v=v):
                self.assertEqual(native.dds_rtps_u32(DOC, p, v)["value"], v)

    def test_native_capnp_canonical(self):
        p = self.p("capnp_canonical_u32")
        for v in VALUES:
            with self.subTest(v=v):
                self.assertEqual(native.capnp_canonical_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.capnp_canonical_u32(DOC, p, "4294967296")

    def test_native_quic_datagram_loopback(self):
        p = self.p("quic_datagram_u32")
        for v in EXCHANGED:
            with self.subTest(v=v):
                self.assertEqual(native.quic_datagram_u32(DOC, p, v)["value"], v)

    def test_native_ocpp_j_data_loopback(self):
        p = self.p("ocpp_j_data_u32")
        for v in EXCHANGED:
            with self.subTest(v=v):
                self.assertEqual(native.ocpp_j_data_u32(DOC, p, v)["value"], v)

    def test_native_canopen_sdo_loopback(self):
        p = self.p("canopen_sdo_u32")
        for v in EXCHANGED:
            with self.subTest(v=v):
                self.assertEqual(native.canopen_sdo_u32(DOC, p, v)["value"], v)

    def test_native_uds_isotp_loopback(self):
        p = self.p("uds_isotp_u32")
        for v in EXCHANGED:
            with self.subTest(v=v):
                self.assertEqual(native.uds_isotp_u32(DOC, p, v)["value"], v)

    def test_native_doip_uds_tcp_loopback(self):
        p = self.p("doip_uds_tcp_u32")
        for v in EXCHANGED:
            with self.subTest(v=v):
                self.assertEqual(native.doip_uds_tcp_u32(DOC, p, v)["value"], v)

    def test_native_opcua_variable_loopback(self):
        p = self.p("opcua_variable_u32")
        for v in EXCHANGED:
            with self.subTest(v=v):
                self.assertEqual(native.opcua_variable_u32(DOC, p, v)["value"], v)

    def test_native_lin_ldf_signal(self):
        p = self.p("lin_ldf_signal_u32")
        for v in VALUES:
            self.assertEqual(native.lin_ldf_signal_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.lin_ldf_signal_u32(DOC, p, "4294967296")

    def test_native_reqif_attribute(self):
        p = self.p("reqif_attribute_u32")
        for v in VALUES:
            self.assertEqual(native.reqif_attribute_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.reqif_attribute_u32(DOC, p, "-1")

    def test_native_etsi_its_cam(self):
        p = self.p("etsi_its_cam_uper_u32")
        for v in VALUES:
            self.assertEqual(native.etsi_its_cam_uper_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.etsi_its_cam_uper_u32(DOC, p, "4294967296")

    def test_native_sae_j2735_bsm(self):
        p = self.p("sae_j2735_bsm_uper_u32")
        for v in VALUES:
            self.assertEqual(native.sae_j2735_bsm_uper_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.sae_j2735_bsm_uper_u32(DOC, p, "-1")

    def test_native_j1939_tp_bam(self):
        p = self.p("j1939_tp_bam_u32")
        for v in EXCHANGED:
            self.assertEqual(native.j1939_tp_bam_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.j1939_tp_bam_u32(DOC, p, "4294967296")


    def test_native_a2a_jsonrpc(self):
        p = self.p("a2a_jsonrpc_u32")
        for v in EXCHANGED:
            self.assertEqual(native.a2a_jsonrpc_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.a2a_jsonrpc_u32(DOC, p, "4294967296")

    def test_native_amqp1_message(self):
        p = self.p("amqp1_message_u32")
        for v in EXCHANGED:
            self.assertEqual(native.amqp1_message_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.amqp1_message_u32(DOC, p, "4294967296")

    def test_native_someip_message(self):
        p = self.p("someip_message_u32")
        for v in EXCHANGED:
            with self.subTest(v=v):
                self.assertEqual(native.someip_message_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.someip_message_u32(DOC, p, "4294967296")

    def test_native_ethercat_dlpdu(self):
        p = self.p("ethercat_dlpdu_u32")
        for v in EXCHANGED:
            with self.subTest(v=v):
                self.assertEqual(native.ethercat_dlpdu_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.ethercat_dlpdu_u32(DOC, p, "4294967296")

    def test_native_ptp_v2_timing(self):
        p = self.p("ptp_v2_timing_u32")
        for v in EXCHANGED:
            with self.subTest(v=v):
                self.assertEqual(native.ptp_v2_timing_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.ptp_v2_timing_u32(DOC, p, "4294967296")

    def test_native_enip_tcp_cip(self):
        p = self.p("enip_tcp_cip_u32")
        for v in EXCHANGED:
            with self.subTest(v=v):
                self.assertEqual(native.enip_tcp_cip_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.enip_tcp_cip_u32(DOC, p, "4294967296")

    def test_native_profinet_dcp_rtc(self):
        p = self.p("profinet_dcp_rtc_u32")
        for v in EXCHANGED:
            with self.subTest(v=v):
                self.assertEqual(native.profinet_dcp_rtc_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.profinet_dcp_rtc_u32(DOC, p, "4294967296")

    def test_native_ble_att(self):
        p = self.p("ble_att_u32")
        for v in EXCHANGED:
            with self.subTest(v=v):
                self.assertEqual(native.ble_att_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.ble_att_u32(DOC, p, "4294967296")

    def test_native_odx_dop(self):
        p = self.p("odx_dop_u32")
        for v in EXCHANGED:
            with self.subTest(v=v):
                self.assertEqual(native.odx_dop_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.odx_dop_u32(DOC, p, "4294967296")

    def test_native_xcp_can(self):
        p = self.p("xcp_can_u32")
        for v in VALUES:
            with self.subTest(v=v):
                self.assertEqual(native.xcp_can_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.xcp_can_u32(DOC, p, "4294967296")

if __name__ == "__main__":
    unittest.main()
