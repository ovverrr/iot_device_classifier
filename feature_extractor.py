import pyshark
import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import Optional, List, Tuple
import os


@dataclass
class PacketFeatures:
    """数据包特征结构"""
    ip_len: int = 0
    ip_chk: int = 0
    ip_version: int = 4
    ip_ttl: int = 0
    ip_df: int = 0
    ip_mf: int = 0
    ip_rb: int = 0
    ip_dscp: int = 0
    ip_ecn: int = 0
    tcp_srcport: int = 0
    tcp_dstport: int = 0
    tcp_len: int = 0
    tcp_chk: int = 0
    tcp_winsize: int = 0
    tcp_load: int = 0
    tcp_time_delta: float = 0.0
    tcp_time_relative: float = 0.0
    udp_srcport: int = 0
    udp_dstport: int = 0
    udp_len: int = 0
    udp_chk: int = 0
    udp_load: int = 0
    udp_time_delta: float = 0.0
    udp_time_relative: float = 0.0
    tls_len: int = 0


class FeatureExtractor:
    """特征提取器：从pcap文件中提取网络流量特征"""
    
    def __init__(self, tshark_path: Optional[str] = None):
        self.tshark_path = tshark_path
    
    def extract_from_pcap(self, pcap_path: str) -> pd.DataFrame:
        """从pcap文件提取特征，返回DataFrame"""
        features_list = []
        
        try:
            cap = pyshark.FileCapture(
                input_file=pcap_path,
                tshark_path=self.tshark_path,
                only_summaries=False,
                display_filter='ip'
            )
            
            for packet in cap:
                features = self._extract_packet_features(packet)
                features_list.append(features)
            
            cap.close()
        except Exception as e:
            print(f"Error processing pcap: {e}")
            return pd.DataFrame()
        
        if not features_list:
            return pd.DataFrame()
        
        # 转换为DataFrame
        df = self._features_to_dataframe(features_list)
        return df
    
    def _extract_packet_features(self, pkt) -> PacketFeatures:
        """从单个数据包提取特征"""
        features = PacketFeatures()
        
        # 提取IP层特征
        if 'ip' in pkt:
            ip_pkt = pkt.ip
            features.ip_len = int(ip_pkt.len) if hasattr(ip_pkt, 'len') else 0
            features.ip_chk = int(ip_pkt.checksum, 16) if hasattr(ip_pkt, 'checksum') else 0
            features.ip_version = int(ip_pkt.version) if hasattr(ip_pkt, 'version') else 4
            features.ip_ttl = int(ip_pkt.ttl) if hasattr(ip_pkt, 'ttl') else 0
            features.ip_df = 1 if hasattr(ip_pkt, 'flags_df') and ip_pkt.flags_df == 'True' else 0
            features.ip_mf = 1 if hasattr(ip_pkt, 'flags_mf') and ip_pkt.flags_mf == 'True' else 0
            features.ip_rb = 1 if hasattr(ip_pkt, 'flags_rb') and ip_pkt.flags_rb == 'True' else 0
            features.ip_dscp = int(ip_pkt.dsfield_dscp) if hasattr(ip_pkt, 'dsfield_dscp') else 0
            features.ip_ecn = int(ip_pkt.dsfield_ecn) if hasattr(ip_pkt, 'dsfield_ecn') else 0
        
        # 提取TCP层特征
        if 'tcp' in pkt:
            tcp_pkt = pkt.tcp
            features.tcp_srcport = int(tcp_pkt.srcport) if hasattr(tcp_pkt, 'srcport') else 0
            features.tcp_dstport = int(tcp_pkt.dstport) if hasattr(tcp_pkt, 'dstport') else 0
            features.tcp_len = int(tcp_pkt.len) if hasattr(tcp_pkt, 'len') else 0
            features.tcp_chk = int(tcp_pkt.checksum, 16) if hasattr(tcp_pkt, 'checksum') else 0
            features.tcp_winsize = int(tcp_pkt.window_size) if hasattr(tcp_pkt, 'window_size') else 0
            if hasattr(tcp_pkt, 'payload') and tcp_pkt.payload:
                try:
                    features.tcp_load = sum([int(l, 16) for l in tcp_pkt.payload.split(':')[:4]])
                except:
                    features.tcp_load = 0
            features.tcp_time_delta = float(tcp_pkt.time_delta) if hasattr(tcp_pkt, 'time_delta') else 0.0
            features.tcp_time_relative = float(tcp_pkt.time_relative) if hasattr(tcp_pkt, 'time_relative') else 0.0
        
        # 提取UDP层特征
        if 'udp' in pkt:
            udp_pkt = pkt.udp
            features.udp_srcport = int(udp_pkt.srcport) if hasattr(udp_pkt, 'srcport') else 0
            features.udp_dstport = int(udp_pkt.dstport) if hasattr(udp_pkt, 'dstport') else 0
            features.udp_len = int(udp_pkt.length) if hasattr(udp_pkt, 'length') else 0
            features.udp_chk = int(udp_pkt.checksum, 16) if hasattr(udp_pkt, 'checksum') else 0
            if hasattr(udp_pkt, 'payload') and udp_pkt.payload:
                try:
                    features.udp_load = sum([int(l, 16) for l in udp_pkt.payload.split(':')[:4]])
                except:
                    features.udp_load = 0
            features.udp_time_delta = float(udp_pkt.time_delta) if hasattr(udp_pkt, 'time_delta') else 0.0
            features.udp_time_relative = float(udp_pkt.time_relative) if hasattr(udp_pkt, 'time_relative') else 0.0
        
        # 提取TLS层特征
        try:
            tls_pkt = pkt.tls
            features.tls_len = int(tls_pkt.record_length) if hasattr(tls_pkt, 'record_length') else 0
        except:
            pass
        
        return features
    
    def _features_to_dataframe(self, features_list: List[PacketFeatures]) -> pd.DataFrame:
        """将特征列表转换为DataFrame"""
        data = []
        for f in features_list:
            row = [
                f.ip_len, f.ip_chk, f.ip_version, f.ip_ttl,
                f.ip_df, f.ip_mf, f.ip_rb, f.ip_dscp, f.ip_ecn,
                f.tcp_srcport, f.tcp_dstport, f.tcp_len, f.tcp_chk,
                f.tcp_winsize, f.tcp_load, f.tcp_time_delta, f.tcp_time_relative,
                f.udp_srcport, f.udp_dstport, f.udp_len, f.udp_chk,
                f.udp_load, f.udp_time_delta, f.udp_time_relative,
                f.tls_len
            ]
            data.append(row)
        
        columns = [
            'ip_len', 'ip_chk', 'ip_version', 'ip_ttl',
            'ip_df', 'ip_mf', 'ip_rb', 'ip_dscp', 'ip_ecn',
            'tcp_srcport', 'tcp_dstport', 'tcp_len', 'tcp_chk',
            'tcp_winsize', 'tcp_load', 'tcp_time_delta', 'tcp_time_relative',
            'udp_srcport', 'udp_dstport', 'udp_len', 'udp_chk',
            'udp_load', 'udp_time_delta', 'udp_time_relative',
            'tls_len'
        ]
        
        return pd.DataFrame(data, columns=columns)
    
    def aggregate_features(self, df: pd.DataFrame) -> np.ndarray:
        """聚合特征：将多个数据包的特征聚合为一个特征向量"""
        if df.empty:
            return np.zeros(25)
        
        # 计算统计特征
        aggregated = []
        for col in df.columns:
            values = df[col].values
            aggregated.extend([
                np.mean(values),      # 均值
                np.std(values),       # 标准差
                np.min(values),       # 最小值
                np.max(values),       # 最大值
                np.median(values)     # 中位数
            ])
        
        return np.array(aggregated)
