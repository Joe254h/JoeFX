// Original JoeFX source. MIT licence. No broker credentials or DLLs.
#ifndef JOEFX_COMMON_MQH
#define JOEFX_COMMON_MQH

#define JFX_MAGIC 760091
#define JFX_URL "http://127.0.0.1:8765"

input string BridgeKey="";
input bool DemoExecutionEnabled=false;
input double MaxLots=1.0;
// MT4 has no independent current server clock. Confirm this value with broker.
input int ServerUtcOffsetMinutes=9999;

bool JfxGoldSymbol(string symbol) {
   StringToUpper(symbol);
   return StringSubstr(symbol,0,6)=="XAUUSD" && StringSubstr(symbol,0,9)!="XAUUSD247";
}
bool JfxSupportedName(string symbol) {
   StringToUpper(symbol);
   if(StringSubstr(symbol,0,9)=="XAUUSD247") return false;
   if(StringSubstr(symbol,0,6)!="EURUSD" && StringSubstr(symbol,0,6)!="XAUUSD") return false;
   if(StringLen(symbol)==6) return true;
   int start=6,c=StringGetCharacter(symbol,start);
   if(c==46||c==95||c==45) start++;
   int remaining=StringLen(symbol)-start;
   if(remaining<1||remaining>8) return false;
   for(int i=start;i<StringLen(symbol);i++) {
      c=StringGetCharacter(symbol,i);
      if(!((c>=48&&c<=57)||(c>=65&&c<=90))) return false;
   }
   return true;
}
double JfxSpreadLimit(string symbol,double point) { return JfxGoldSymbol(symbol)?.60:25*point; }
double JfxSlipPrice(string symbol,double point) { return JfxGoldSymbol(symbol)?.05:3*point; }
int JfxDeviationPoints() {
   double point=SymbolInfoDouble(Symbol(),SYMBOL_POINT);
   if(point<=0) return 0;
   return (int)MathMax(1,MathFloor(JfxSlipPrice(Symbol(),point)/point+1e-8));
}

struct JfxNode { int parent; int kind; string key; string value; };
class JfxJson
{
private:
   string text; int pos; JfxNode nodes[];
   void Space() { while(pos<StringLen(text) && StringGetCharacter(text,pos)<=32) pos++; }
   int Add(int parent,int kind,string key,string value) {
      int n=ArraySize(nodes); if(n>=512) return -1;
      ArrayResize(nodes,n+1); nodes[n].parent=parent; nodes[n].kind=kind;
      nodes[n].key=key; nodes[n].value=value; return n;
   }
   bool ReadString(string &out) {
      if(StringGetCharacter(text,pos)!=34) return false; pos++; out="";
      while(pos<StringLen(text)) {
         ushort c=StringGetCharacter(text,pos++);
         if(c==34) return true;
         if(c<32) return false;
         if(c!=92) { out+=ShortToString(c); continue; }
         if(pos>=StringLen(text)) return false;
         c=StringGetCharacter(text,pos++);
         if(c==34 || c==92 || c==47) out+=ShortToString(c);
         else if(c==110) out+="\n"; else if(c==114) out+="\r"; else if(c==116) out+="\t";
         else if(c==98) out+=ShortToString(8); else if(c==102) out+=ShortToString(12);
         else if(c==117) {
            int code=0;
            for(int j=0;j<4;j++) {
               if(pos>=StringLen(text)) return false;
               int h=(int)StringGetCharacter(text,pos++),v=-1;
               if(h>=48 && h<=57) v=h-48; else if(h>=65 && h<=70) v=h-55; else if(h>=97 && h<=102) v=h-87;
               if(v<0) return false; code=code*16+v;
            }
            // Surrogate escapes are rejected rather than interpreted incorrectly.
            if(code>=55296 && code<=57343) return false;
            out+=ShortToString((ushort)code);
         } else return false;
      }
      return false;
   }
   int Value(int parent,string key,int depth) {
      if(depth>12) return -1; Space(); if(pos>=StringLen(text)) return -1;
      ushort c=StringGetCharacter(text,pos); int n;
      if(c==123 || c==91) {
         bool object=(c==123); n=Add(parent,object?1:2,key,""); if(n<0) return -1; pos++; Space();
         int closing=object?125:93;
         if(pos<StringLen(text) && StringGetCharacter(text,pos)==closing) { pos++; return n; }
         while(pos<StringLen(text)) {
            string childkey="";
            if(object) {
               if(!ReadString(childkey)) return -1;
               if(Find(n,childkey)>=0) return -1;
               Space(); if(pos>=StringLen(text) || StringGetCharacter(text,pos++)!=58) return -1;
            }
            if(Value(n,childkey,depth+1)<0) return -1;
            Space(); if(pos>=StringLen(text)) return -1;
            int separator=(int)StringGetCharacter(text,pos++);
            if(separator==closing) return n;
            if(separator!=44) return -1; Space();
         }
         return -1;
      }
      if(c==34) { string value; if(!ReadString(value)) return -1; return Add(parent,3,key,value); }
      int start=pos;
      if(c==116 && StringSubstr(text,pos,4)=="true") { pos+=4; return Add(parent,5,key,"true"); }
      if(c==102 && StringSubstr(text,pos,5)=="false") { pos+=5; return Add(parent,5,key,"false"); }
      if(c==110 && StringSubstr(text,pos,4)=="null") { pos+=4; return Add(parent,6,key,""); }
      if(c==45) pos++;
      if(pos>=StringLen(text)) return -1;
      c=StringGetCharacter(text,pos);
      if(c==48) pos++;
      else if(c>=49 && c<=57) { while(pos<StringLen(text) && StringGetCharacter(text,pos)>=48 && StringGetCharacter(text,pos)<=57) pos++; }
      else return -1;
      if(pos<StringLen(text) && StringGetCharacter(text,pos)==46) {
         pos++; int decimals=pos;
         while(pos<StringLen(text) && StringGetCharacter(text,pos)>=48 && StringGetCharacter(text,pos)<=57) pos++;
         if(decimals==pos) return -1;
      }
      if(pos<StringLen(text) && (StringGetCharacter(text,pos)==101 || StringGetCharacter(text,pos)==69)) {
         pos++; if(pos<StringLen(text) && (StringGetCharacter(text,pos)==43 || StringGetCharacter(text,pos)==45)) pos++;
         int exponent=pos; while(pos<StringLen(text) && StringGetCharacter(text,pos)>=48 && StringGetCharacter(text,pos)<=57) pos++;
         if(exponent==pos) return -1;
      }
      string number=StringSubstr(text,start,pos-start);
      if(!MathIsValidNumber(StringToDouble(number))) return -1;
      return Add(parent,4,key,number);
   }
public:
   bool Parse(string document) { text=document; pos=0; ArrayResize(nodes,0); if(StringLen(document)>65536) return false; if(Value(-1,"",0)!=0) return false; Space(); return pos==StringLen(text); }
   int Find(int parent,string key) { for(int i=0;i<ArraySize(nodes);i++) if(nodes[i].parent==parent && nodes[i].key==key) return i; return -1; }
   int Kind(int n) { return n>=0 && n<ArraySize(nodes)?nodes[n].kind:0; }
   int Count(int parent) { int count=0; for(int i=0;i<ArraySize(nodes);i++) if(nodes[i].parent==parent) count++; return count; }
   int First(int parent) { for(int i=0;i<ArraySize(nodes);i++) if(nodes[i].parent==parent) return i; return -1; }
   bool Text(int parent,string key,string &out) { int n=Find(parent,key); if(Kind(n)!=3) return false; out=nodes[n].value; return true; }
   bool Number(int parent,string key,double &out) { int n=Find(parent,key); if(Kind(n)!=4) return false; out=StringToDouble(nodes[n].value); return MathIsValidNumber(out); }
   bool Boolean(int parent,string key,bool &out) { int n=Find(parent,key); if(Kind(n)!=5) return false; out=nodes[n].value=="true"; return true; }
};

string JfxQuote(string text) {
   string out="\"";
   for(int i=0;i<StringLen(text);i++) {
      ushort c=StringGetCharacter(text,i);
      if(c==34) out+="\\\""; else if(c==92) out+="\\\\";
      else if(c==10) out+="\\n"; else if(c==13) out+="\\r"; else if(c==9) out+="\\t";
      else if(c<32) out+=StringFormat("\\u%04x",(int)c); else out+=ShortToString(c);
   }
   return out+"\"";
}
string JfxNum(double value) { return DoubleToString(value,10); }
string JfxBool(bool value) { return value?"true":"false"; }
string JfxIso(datetime value) { string out=TimeToString(value,TIME_DATE|TIME_SECONDS); StringReplace(out,".","-"); StringReplace(out," ","T"); return out+"Z"; }
datetime JfxDate(string value) {
   if(StringLen(value)<20 || StringSubstr(value,StringLen(value)-1)!="Z") return 0;
   string part=StringSubstr(value,0,19); StringReplace(part,"-","."); StringReplace(part,"T"," "); return StringToTime(part);
}
string JfxUrlEncode(string value) {
   uchar bytes[]; int count=StringToCharArray(value,bytes,0,WHOLE_ARRAY,CP_UTF8); string out="";
   for(int i=0;i<count-1;i++) {
      int c=bytes[i]; if((c>=48&&c<=57)||(c>=65&&c<=90)||(c>=97&&c<=122)||c==45||c==46||c==95||c==126) out+=CharToString((uchar)c);
      else out+=StringFormat("%%%02X",c);
   }
   return out;
}
bool JfxHex(string value,int length) {
   if(StringLen(value)!=length) return false;
   for(int i=0;i<length;i++) { int c=StringGetCharacter(value,i); if(!((c>=48&&c<=57)||(c>=97&&c<=102))) return false; }
   return true;
}
bool JfxProtocolSelfTest() {
   JfxJson json; string value; double number;
   if(!json.Parse("{\"commands\":[{\"server\":\"Demo & Test\",\"volume\":0.01}]}")) return false;
   int array=json.Find(0,"commands"),object=json.First(array);
   if(json.Kind(array)!=2 || json.Count(array)!=1 || !json.Text(object,"server",value) || value!="Demo & Test") return false;
   if(!json.Number(object,"volume",number) || MathAbs(number-.01)>1e-12) return false;
   if(json.Parse("{\"x\":1,\"x\":2}") || json.Parse("{\"x\":NaN}") || json.Parse("{\"x\":01}") || json.Parse("{}junk")) return false;
   if(JfxUrlEncode("A & B")!="A%20%26%20B") return false;
   return true;
}

struct JfxCommand {
   string id,account,platform,server,symbol,side,comment;
   double volume,sl,tp; datetime expires;
};
bool JfxParseCommand(string body,JfxCommand &cmd,bool &empty) {
   empty=false; JfxJson json; if(!json.Parse(body) || json.Kind(0)!=1) return false;
   int array=json.Find(0,"commands"); if(json.Kind(array)!=2 || json.Count(array)>1) return false;
   if(json.Count(array)==0) { empty=true; return true; }
   int item=json.First(array); if(json.Kind(item)!=1 || json.Count(item)!=12) return false;
   string expiry; double magic;
   if(!json.Text(item,"intent_id",cmd.id)||!json.Text(item,"account_id",cmd.account)||!json.Text(item,"platform",cmd.platform)||!json.Text(item,"server",cmd.server)||!json.Text(item,"symbol",cmd.symbol)||!json.Text(item,"side",cmd.side)||!json.Text(item,"comment",cmd.comment)||!json.Text(item,"expires_at",expiry)) return false;
   if(!json.Number(item,"volume",cmd.volume)||!json.Number(item,"stop_loss",cmd.sl)||!json.Number(item,"take_profit",cmd.tp)||!json.Number(item,"magic",magic)) return false;
   cmd.expires=JfxDate(expiry);
   return JfxHex(cmd.id,32) && cmd.comment=="JFX:"+StringSubstr(cmd.id,0,16) && magic==JFX_MAGIC && cmd.expires>0 && cmd.volume>0 && cmd.sl>0 && cmd.tp>0 && (cmd.side=="buy"||cmd.side=="sell");
}

string JfxPlatform() {
#ifdef __MQL5__
   return "MT5";
#else
   return "MT4";
#endif
}
string JfxAccount() {
#ifdef __MQL5__
   return (string)AccountInfoInteger(ACCOUNT_LOGIN);
#else
   return IntegerToString(AccountNumber());
#endif
}
string JfxServer() {
#ifdef __MQL5__
   return AccountInfoString(ACCOUNT_SERVER);
#else
   return AccountServer();
#endif
}
string JfxCurrency() {
#ifdef __MQL5__
   return AccountInfoString(ACCOUNT_CURRENCY);
#else
   return AccountCurrency();
#endif
}
double JfxEquity() {
#ifdef __MQL5__
   return AccountInfoDouble(ACCOUNT_EQUITY);
#else
   return AccountEquity();
#endif
}
double JfxBalance() {
#ifdef __MQL5__
   return AccountInfoDouble(ACCOUNT_BALANCE);
#else
   return AccountBalance();
#endif
}
double JfxFreeMargin() {
#ifdef __MQL5__
   return AccountInfoDouble(ACCOUNT_MARGIN_FREE);
#else
   return AccountFreeMargin();
#endif
}
bool JfxDemo() {
#ifdef __MQL5__
   return AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO;
#else
   return IsDemo();
#endif
}
bool JfxTradeAllowed() {
#ifdef __MQL5__
   return TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) && MQLInfoInteger(MQL_TRADE_ALLOWED) && AccountInfoInteger(ACCOUNT_TRADE_ALLOWED) && AccountInfoInteger(ACCOUNT_TRADE_EXPERT);
#else
   return IsTradeAllowed() && !IsTradeContextBusy();
#endif
}
int JfxExposureCount() {
#ifdef __MQL5__
   return PositionsTotal()+OrdersTotal();
#else
   return OrdersTotal();
#endif
}

string jfx_identity="",jfx_file="";
bool jfx_halted=false,jfx_loss_lock=false,jfx_journal_ok=false;
// Every startup, native halt or off transition must prove the web route disarmed
// before local recovery can report execution enabled again.
bool jfx_disarm_pending=true;
void JfxBeginInitialization() {
   // MQL globals can survive input/symbol/timeframe reinitialization. Reapply
   // this latch on every OnInit, not only when the program is first loaded.
   jfx_disarm_pending=true;
}
double jfx_peak=0,jfx_day_start=0;
string jfx_day="";
string jfx_ids[],jfx_states[],jfx_tickets[];
int jfx_codes[];
bool jfx_acked[];
string jfx_halt_reason="";

bool JfxInitializationStateSelfTest() {
   bool loss_before=jfx_loss_lock,halt_before=jfx_halted;
   for(int cycle=0;cycle<2;cycle++) {
      // Simulate an earlier initialized session that had completed its report.
      jfx_disarm_pending=false;
      JfxBeginInitialization();
      if(!jfx_disarm_pending || jfx_loss_lock!=loss_before || jfx_halted!=halt_before) return false;
   }
   return true;
}

string JfxIdentity() { return JfxPlatform()+"|"+JfxServer()+"|"+JfxAccount(); }
string JfxHash(string value) { uint hash=2166136261; for(int i=0;i<StringLen(value);i++) hash=(hash^(uint)StringGetCharacter(value,i))*16777619; return StringFormat("%08X",hash); }
bool JfxSeen(string id) { for(int i=0;i<ArraySize(jfx_ids);i++) if(jfx_ids[i]==id) return true; return false; }
bool JfxPositiveTicket(string value) {
   if(StringLen(value)<1 || StringLen(value)>24) return false;
   bool positive=false;
   for(int i=0;i<StringLen(value);i++) { int c=StringGetCharacter(value,i); if(c<48||c>57) return false; if(c!=48) positive=true; }
   return positive;
}
bool JfxJournalNumber(string value,double &number) { JfxJson json; return json.Parse("{\"value\":"+value+"}") && json.Number(0,"value",number); }
int JfxIndex(string id) { for(int i=0;i<ArraySize(jfx_ids);i++) if(jfx_ids[i]==id) return i; return -1; }
int JfxAddIntent(string id) {
   int n=ArraySize(jfx_ids); ArrayResize(jfx_ids,n+1); ArrayResize(jfx_states,n+1);
   ArrayResize(jfx_tickets,n+1); ArrayResize(jfx_codes,n+1); ArrayResize(jfx_acked,n+1);
   jfx_ids[n]=id; jfx_states[n]="unknown"; jfx_tickets[n]=""; jfx_codes[n]=0; jfx_acked[n]=false; return n;
}
bool JfxAppend(string line) {
   int handle=FileOpen(jfx_file,FILE_READ|FILE_WRITE|FILE_TXT|FILE_UNICODE|FILE_COMMON);
   if(handle==INVALID_HANDLE) { jfx_journal_ok=false; jfx_halted=true; return false; }
   ResetLastError();
   if(!FileSeek(handle,0,SEEK_END)) { FileClose(handle); jfx_journal_ok=false; jfx_halted=true; return false; }
   uint wrote=FileWriteString(handle,line+"\r\n"); FileFlush(handle); int error=GetLastError(); FileClose(handle);
   if(wrote!=(uint)(2*StringLen(line+"\r\n")) || error!=0) { jfx_journal_ok=false; jfx_halted=true; return false; }
   return true;
}
bool JfxLoadJournal() {
   jfx_identity=JfxIdentity(); jfx_file="JoeFX_"+JfxPlatform()+"_"+JfxAccount()+"_"+JfxHash(JfxServer())+".journal";
   ArrayResize(jfx_ids,0); jfx_halted=false; jfx_halt_reason=""; jfx_loss_lock=false; jfx_peak=0; jfx_day_start=0; jfx_day="";
   bool existed=FileIsExist(jfx_file,FILE_COMMON);
   int created=FileOpen(jfx_file,FILE_READ|FILE_WRITE|FILE_TXT|FILE_UNICODE|FILE_COMMON);
   if(created==INVALID_HANDLE) return false;
   if(FileSize(created)==0) {
      if(existed) { FileClose(created); return false; }
      string first="IDENTITY\t"+JfxQuote(jfx_identity)+"\r\n";
      ResetLastError(); uint written=FileWriteString(created,first); FileFlush(created); int error=GetLastError();
      if(written!=(uint)(2*StringLen(first)) || error!=0) { FileClose(created); return false; }
   }
   if(FileSize(created)>16000000) { FileClose(created); return false; }
   FileClose(created);
   int handle=FileOpen(jfx_file,FILE_READ|FILE_TXT|FILE_UNICODE|FILE_COMMON);
   if(handle==INVALID_HANDLE) return false;
   string header=FileReadString(handle);
   if(header!="IDENTITY\t"+JfxQuote(jfx_identity)) { FileClose(handle); return false; }
   while(!FileIsEnding(handle)) {
      string line=FileReadString(handle),parts[];
      if(StringLen(line)>2048) { FileClose(handle); return false; }
      int count=StringSplit(line,9,parts);
      if(count==0 || line=="") continue;
      if(parts[0]=="INTENT" && count==3 && JfxHex(parts[1],32)) {
         if(JfxSeen(parts[1])) { FileClose(handle); return false; }
         JfxAddIntent(parts[1]);
         // A pre-send record is durable. A restart never retries it.
      } else if(parts[0]=="BASE" && count==5) {
         jfx_day=parts[1];
         if(!JfxJournalNumber(parts[2],jfx_day_start)||!JfxJournalNumber(parts[3],jfx_peak)||(parts[4]!="0"&&parts[4]!="1")||StringSubstr(JfxIso(JfxDate(jfx_day+"T00:00:00Z")),0,10)!=jfx_day) { FileClose(handle); return false; }
         if(parts[4]=="1") jfx_loss_lock=true;
         if(jfx_day_start<0||jfx_peak<=0||jfx_peak<jfx_day_start) { FileClose(handle); return false; }
      } else if(parts[0]=="HALT" && count==2) { jfx_halted=true; jfx_halt_reason=parts[1]; }
      else if(parts[0]=="RESULT" && count==5) {
         int index=JfxIndex(parts[1]);
         if(index<0 || (parts[2]!="filled" && parts[2]!="rejected" && parts[2]!="unknown")) { FileClose(handle); return false; }
         double code;
         if(!JfxJournalNumber(parts[4],code)||MathFloor(code)!=code||MathAbs(code)>2147483647) { FileClose(handle); return false; }
         jfx_states[index]=parts[2]; jfx_tickets[index]=parts[3]=="0"?"":parts[3]; jfx_codes[index]=(int)code;
         if((jfx_tickets[index]!=""&&!JfxPositiveTicket(jfx_tickets[index])) || (parts[2]=="filled" && (!JfxPositiveTicket(parts[3]) || code!=(JfxPlatform()=="MT5"?10009:0))) || (parts[2]=="rejected" && (parts[3]!="0" || (code>=0&&!JfxDefiniteReject((int)code))))) { FileClose(handle); return false; }
      } else if(parts[0]=="ACK" && count==2) {
         int index=JfxIndex(parts[1]); if(index<0) { FileClose(handle); return false; } jfx_acked[index]=true;
      } else if(parts[0]=="OBSERVED" && count==3) {
         int index=JfxIndex(parts[1]); if(index<0) { FileClose(handle); return false; }
         if(!JfxPositiveTicket(parts[2])) { FileClose(handle); return false; }
         jfx_states[index]="observed"; jfx_tickets[index]=parts[2]; jfx_acked[index]=true;
      } else if(parts[0]=="RESUME" && count==2 && parts[1]=="affirmative-reconciliation") {
         jfx_halted=false; jfx_halt_reason="";
      }
      else { FileClose(handle); return false; }
   }
   FileClose(handle);
   for(int i=0;i<ArraySize(jfx_ids);i++) if(!jfx_acked[i] || jfx_states[i]=="unknown") {
      jfx_halted=true; if(jfx_halt_reason=="") jfx_halt_reason="uncertain broker outcome";
   }
   jfx_journal_ok=true; return true;
}
bool JfxUpdateBaseline() {
   double equity=JfxEquity(); if(!MathIsValidNumber(equity)) { JfxHalt("invalid broker equity"); return false; }
   string day=StringSubstr(JfxIso(TimeGMT()),0,10); bool changed=false;
   if(equity<0) {
      if(jfx_peak>0) { jfx_loss_lock=true; JfxAppend("BASE\t"+jfx_day+"\t"+JfxNum(jfx_day_start)+"\t"+JfxNum(jfx_peak)+"\t1"); }
      return false;
   }
   if(jfx_peak<=0 && equity<=0) return false;
   if(jfx_peak<=0) { jfx_peak=equity; jfx_day_start=equity; jfx_day=day; changed=true; }
   if(day!=jfx_day) { jfx_day=day; jfx_day_start=equity; changed=true; }
   if(equity>jfx_peak) { jfx_peak=equity; changed=true; }
   if(equity<=jfx_day_start*.98 || equity<=jfx_peak*.92) { if(!jfx_loss_lock) changed=true; jfx_loss_lock=true; }
   if(changed && !JfxAppend("BASE\t"+jfx_day+"\t"+JfxNum(jfx_day_start)+"\t"+JfxNum(jfx_peak)+"\t"+(jfx_loss_lock?"1":"0"))) return false;
   return !jfx_loss_lock;
}
void JfxHalt(string reason) { jfx_halted=true; jfx_halt_reason=reason; JfxAppend("HALT\t"+reason); Print("JoeFX halted: ",reason,". Observe/reconcile before a reviewed restart; no new entries."); }
bool JfxRecordIntent(JfxCommand &cmd) {
   if(JfxSeen(cmd.id)) return false;
   if(!JfxAppend("INTENT\t"+cmd.id+"\tattempting")) return false;
   JfxAddIntent(cmd.id); return true;
}

bool JfxOffset(int &seconds) {
#ifdef __MQL5__
   long raw=(long)TimeTradeServer()-(long)TimeGMT();
   if(TimeTradeServer()<=0 || MathAbs((double)raw)>14*3600) return false;
   seconds=(int)(MathRound((double)raw/900.0)*900);
   return MathAbs((double)(raw-seconds))<=60;
#else
   if(ServerUtcOffsetMinutes==9999 || ServerUtcOffsetMinutes < -840 || ServerUtcOffsetMinutes>840 || ServerUtcOffsetMinutes%15!=0) return false;
   seconds=ServerUtcOffsetMinutes*60; return true;
#endif
}
bool JfxSymbolSupported() {
   return JfxSupportedName(Symbol()) && Period()==PERIOD_H1;
}
bool JfxReady() { return DemoExecutionEnabled && JfxDemo() && JfxCurrency()=="USD" && JfxSymbolSupported() && jfx_journal_ok && !jfx_halted && !jfx_loss_lock && JfxTradeAllowed(); }
bool JfxHttp(string method,string path,string body,string &response) {
   char data[],result[]; string result_headers;
   int count=StringToCharArray(body,data,0,WHOLE_ARRAY,CP_UTF8); if(count>0) ArrayResize(data,count-1);
   string headers="Content-Type: application/json\r\nX-JoeFX-Bridge-Key: "+BridgeKey+"\r\n";
   ResetLastError(); int status=WebRequest(method,JFX_URL+path,headers,3000,data,result,result_headers);
   if(status!=200) { Print("JoeFX HTTP unavailable: status=",status," error=",GetLastError(),". Check local server and URL allowlist; no order retry."); return false; }
   if(ArraySize(result)>65536) { Print("JoeFX rejected oversized response"); return false; }
   response=CharArrayToString(result,0,WHOLE_ARRAY,CP_UTF8); return true;
}
void JfxAck(JfxCommand &cmd,string status,string ticket,int retcode,string message) {
   string body="{\"intent_id\":"+JfxQuote(cmd.id)+",\"account_id\":"+JfxQuote(cmd.account)+",\"platform\":"+JfxQuote(cmd.platform)+",\"server\":"+JfxQuote(cmd.server)+",\"status\":"+JfxQuote(status)+",\"ticket\":"+JfxQuote(ticket)+",\"retcode\":"+IntegerToString(retcode)+",\"message\":"+JfxQuote(message)+"}",response;
   int index=JfxIndex(cmd.id);
   if(JfxAppend("RESULT\t"+cmd.id+"\t"+status+"\t"+(ticket==""?"0":ticket)+"\t"+IntegerToString(retcode)) && index>=0) {
      jfx_states[index]=status; jfx_tickets[index]=ticket; jfx_codes[index]=retcode;
   }
   if(!JfxHttp("POST","/api/bridge/ack",body,response)) JfxHalt("acknowledgement unavailable");
   else {
      JfxJson json; bool accepted=false; string acknowledged;
      if(!json.Parse(response) || !json.Boolean(0,"ok",accepted) || !accepted) JfxHalt("acknowledgement unavailable");
      else if(json.Text(0,"status",acknowledged) && acknowledged!=status) {
         if(index>=0) { jfx_states[index]="unknown"; JfxAppend("RESULT\t"+cmd.id+"\tunknown\t"+(ticket==""?"0":ticket)+"\t"+IntegerToString(retcode)); }
         JfxHalt("uncertain broker outcome");
      } else if(index>=0 && JfxAppend("ACK\t"+cmd.id)) jfx_acked[index]=true;
   }
   if(status=="unknown") JfxHalt("uncertain broker outcome");
}

string JfxAccountJson() {
   return "{\"account_id\":"+JfxQuote(JfxAccount())+",\"platform\":"+JfxQuote(JfxPlatform())+",\"server\":"+JfxQuote(JfxServer())+",\"currency\":"+JfxQuote(JfxCurrency())+",\"balance\":"+JfxNum(JfxBalance())+",\"equity\":"+JfxNum(JfxEquity())+",\"free_margin\":"+JfxNum(JfxFreeMargin())+",\"is_demo\":"+JfxBool(JfxDemo())+"}";
}
bool JfxMargin(double &margin) {
#ifdef __MQL5__
   double buy=0,sell=0;
   if(!OrderCalcMargin(ORDER_TYPE_BUY,Symbol(),1,SymbolInfoDouble(Symbol(),SYMBOL_ASK),buy) || !OrderCalcMargin(ORDER_TYPE_SELL,Symbol(),1,SymbolInfoDouble(Symbol(),SYMBOL_BID),sell)) return false;
   margin=MathMax(buy,sell);
#else
   margin=MarketInfo(Symbol(),MODE_MARGINREQUIRED);
#endif
   return MathIsValidNumber(margin) && margin>0;
}
bool JfxMarket(string &spec,string &quote,int offset) {
   MqlTick tick; if(!SymbolInfoTick(Symbol(),tick) || tick.bid<=0 || tick.ask<tick.bid) return false;
   double margin,ticksize=SymbolInfoDouble(Symbol(),SYMBOL_TRADE_TICK_SIZE),tickvalue=SymbolInfoDouble(Symbol(),SYMBOL_TRADE_TICK_VALUE);
#ifdef __MQL5__
   tickvalue=MathMax(tickvalue,SymbolInfoDouble(Symbol(),SYMBOL_TRADE_TICK_VALUE_LOSS));
#endif
   if(ticksize<=0 || tickvalue<=0 || !JfxMargin(margin)) return false;
   spec="{\"symbol\":"+JfxQuote(Symbol())+",\"tick_size\":"+JfxNum(ticksize)+",\"tick_value\":"+JfxNum(tickvalue)+",\"volume_min\":"+JfxNum(SymbolInfoDouble(Symbol(),SYMBOL_VOLUME_MIN))+",\"volume_max\":"+JfxNum(SymbolInfoDouble(Symbol(),SYMBOL_VOLUME_MAX))+",\"volume_step\":"+JfxNum(SymbolInfoDouble(Symbol(),SYMBOL_VOLUME_STEP))+",\"digits\":"+IntegerToString((int)SymbolInfoInteger(Symbol(),SYMBOL_DIGITS))+",\"stops_level_points\":"+IntegerToString((int)SymbolInfoInteger(Symbol(),SYMBOL_TRADE_STOPS_LEVEL))+",\"point\":"+JfxNum(SymbolInfoDouble(Symbol(),SYMBOL_POINT))+",\"margin_per_lot\":"+JfxNum(margin)+"}";
   quote="{\"bid\":"+JfxNum(tick.bid)+",\"ask\":"+JfxNum(tick.ask)+",\"time\":"+JfxQuote(JfxIso((datetime)((long)tick.time-offset)))+"}";
   return true;
}
string JfxPositionRow(string ticket,string symbol,string side,double volume,double sl,string comment,long magic) {
   return "{\"ticket\":"+JfxQuote(ticket)+",\"symbol\":"+JfxQuote(symbol)+",\"side\":"+JfxQuote(side)+",\"volume\":"+JfxNum(volume)+",\"stop_loss\":"+JfxNum(sl)+",\"comment\":"+JfxQuote(comment)+",\"magic\":"+(string)magic+"}";
}
string JfxPositions() {
   string out="["; int count=0;
#ifdef __MQL5__
   for(int i=0;i<PositionsTotal();i++) {
      ulong ticket=PositionGetTicket(i); if(ticket==0) continue;
      if(count++>0) out+=",";
      out+=JfxPositionRow((string)ticket,PositionGetString(POSITION_SYMBOL),PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?"buy":"sell",PositionGetDouble(POSITION_VOLUME),PositionGetDouble(POSITION_SL),PositionGetString(POSITION_COMMENT),PositionGetInteger(POSITION_MAGIC));
   }
   for(int j=0;j<OrdersTotal();j++) {
      ulong ticket=OrderGetTicket(j); if(ticket==0) continue;
      if(count++>0) out+=",";
      out+=JfxPositionRow((string)ticket,OrderGetString(ORDER_SYMBOL),"pending",OrderGetDouble(ORDER_VOLUME_CURRENT),OrderGetDouble(ORDER_SL),OrderGetString(ORDER_COMMENT),OrderGetInteger(ORDER_MAGIC));
   }
#else
   for(int i=0;i<OrdersTotal();i++) {
      if(!OrderSelect(i,SELECT_BY_POS,MODE_TRADES)) continue;
      if(count++>0) out+=",";
      string side=OrderType()==OP_BUY?"buy":OrderType()==OP_SELL?"sell":"pending";
      out+=JfxPositionRow(IntegerToString(OrderTicket()),OrderSymbol(),side,OrderLots(),OrderStopLoss(),OrderComment(),OrderMagicNumber());
   }
#endif
   return out+"]";
}
string JfxHistoryRow(string ticket,string symbol,string side,string comment,long magic,string status) {
   return "{\"ticket\":"+JfxQuote(ticket)+",\"symbol\":"+JfxQuote(symbol)+",\"side\":"+JfxQuote(side)+",\"comment\":"+JfxQuote(comment)+",\"magic\":"+(string)magic+",\"status\":"+JfxQuote(status)+"}";
}
string JfxHistory() {
   string out="["; int count=0;
#ifdef __MQL5__
   if(!HistorySelect(TimeCurrent()-30*86400,TimeCurrent())) return "[]";
   for(int i=HistoryDealsTotal()-1;i>=0 && count<2000;i--) {
      ulong ticket=HistoryDealGetTicket(i); if(ticket==0) continue;
      long type=HistoryDealGetInteger(ticket,DEAL_TYPE); if(type!=DEAL_TYPE_BUY && type!=DEAL_TYPE_SELL) continue;
      if(count++>0) out+=",";
      string state=HistoryDealGetInteger(ticket,DEAL_ENTRY)==DEAL_ENTRY_IN?"filled":"closed";
      out+=JfxHistoryRow((string)ticket,HistoryDealGetString(ticket,DEAL_SYMBOL),type==DEAL_TYPE_BUY?"buy":"sell",HistoryDealGetString(ticket,DEAL_COMMENT),HistoryDealGetInteger(ticket,DEAL_MAGIC),state);
   }
#else
   for(int i=OrdersHistoryTotal()-1;i>=0 && count<2000;i--) {
      if(!OrderSelect(i,SELECT_BY_POS,MODE_HISTORY) || OrderCloseTime()<TimeCurrent()-30*86400) continue;
      if(OrderType()!=OP_BUY && OrderType()!=OP_SELL) continue;
      if(count++>0) out+=",";
      out+=JfxHistoryRow(IntegerToString(OrderTicket()),OrderSymbol(),OrderType()==OP_BUY?"buy":"sell",OrderComment(),OrderMagicNumber(),"closed");
   }
#endif
   return out+"]";
}
bool JfxCandles(string &out,int offset) {
   MqlRates rates[]; int copied=CopyRates(Symbol(),PERIOD_H1,1,600,rates);
   if(copied<60) return false; out="[";
   for(int i=0;i<copied;i++) {
      if(i>0) out+=",";
      out+="{\"time\":"+JfxQuote(JfxIso((datetime)((long)rates[i].time-offset)))+",\"open\":"+JfxNum(rates[i].open)+",\"high\":"+JfxNum(rates[i].high)+",\"low\":"+JfxNum(rates[i].low)+",\"close\":"+JfxNum(rates[i].close)+",\"volume\":"+JfxNum((double)rates[i].tick_volume)+"}";
   }
   out+="]"; return true;
}
bool JfxAcceptDisarmReport(bool reported_enabled,bool server_armed) { return reported_enabled || !server_armed; }
bool JfxSnapshot(bool &kill,bool &server_disarmed) {
   int offset; string spec,quote,candles,response;
   if(!JfxOffset(offset)) { Print("JoeFX needs a verified server UTC offset; observation/entries paused."); return false; }
   if(!JfxMarket(spec,quote,offset) || !JfxCandles(candles,offset)) { Print("JoeFX waiting for valid broker metadata and at least 60 closed H1 bars."); return false; }
   if(!JfxReady()) jfx_disarm_pending=true;
   bool reported_enabled=JfxReady() && !jfx_disarm_pending;
   string body="{\"protocol\":1,\"account\":"+JfxAccountJson()+",\"spec\":"+spec+",\"quote\":"+quote+",\"positions\":"+JfxPositions()+",\"candles\":"+candles+",\"history\":"+JfxHistory()+",\"execution_enabled\":"+JfxBool(reported_enabled)+"}";
   if(StringLen(body)>1900000 || !JfxHttp("POST","/api/bridge/snapshot",body,response)) return false;
   JfxJson json; bool ok=false,armed=true;
   if(!json.Parse(response) || !json.Boolean(0,"ok",ok) || !ok || !json.Boolean(0,"kill_switch",kill) || !json.Boolean(0,"armed",armed)) return false;
   server_disarmed=!armed;
   if(!JfxAcceptDisarmReport(reported_enabled,armed)) {
      jfx_disarm_pending=true;
      Print("JoeFX waiting for explicit server disarm confirmation; entries and recovery remain paused.");
      return false;
   }
   if(!reported_enabled && server_disarmed) jfx_disarm_pending=false;
   return true;
}

bool JfxGuard(JfxCommand &cmd,string &reason,double &validated_entry) {
   // This unconditional gate is independent of all web/server output.
   if(!JfxDemo()) { reason="Real/contest account execution is unavailable"; return false; }
   if(!JfxReady() || !JfxUpdateBaseline()) { reason="Demo execution/terminal/risk latch is not ready"; return false; }
   if(JfxIdentity()!=jfx_identity || cmd.account!=JfxAccount() || cmd.platform!=JfxPlatform() || cmd.server!=JfxServer() || cmd.symbol!=Symbol()) { reason="Account/server/platform/symbol identity mismatch"; return false; }
   datetime now=TimeGMT(); if(cmd.expires<=now || cmd.expires>now+15) { reason="Command expired or invalid future expiry"; return false; }
   if(JfxExposureCount()!=0) { reason="Existing account position/pending order blocks entry"; return false; }
   MqlTick tick; int offset;
   if(!SymbolInfoTick(Symbol(),tick) || !JfxOffset(offset)) { reason="Missing quote or verified UTC offset"; return false; }
   long age=(long)now-((long)tick.time-offset);
   double point=SymbolInfoDouble(Symbol(),SYMBOL_POINT),ts=SymbolInfoDouble(Symbol(),SYMBOL_TRADE_TICK_SIZE),tv=SymbolInfoDouble(Symbol(),SYMBOL_TRADE_TICK_VALUE);
#ifdef __MQL5__
   tv=MathMax(tv,SymbolInfoDouble(Symbol(),SYMBOL_TRADE_TICK_VALUE_LOSS));
#endif
   if(age < -2 || age>15 || tick.bid<=0 || tick.ask<tick.bid || point<=0 || ts<=0 || tv<=0 || tick.ask-tick.bid>JfxSpreadLimit(Symbol(),point)+point*1e-8) { reason="Stale/invalid quote, tick value or excessive observed spread"; return false; }
   double minimum=SymbolInfoDouble(Symbol(),SYMBOL_VOLUME_MIN),maximum=SymbolInfoDouble(Symbol(),SYMBOL_VOLUME_MAX),step=SymbolInfoDouble(Symbol(),SYMBOL_VOLUME_STEP);
   if(!MathIsValidNumber(cmd.volume)||step<=0||cmd.volume<minimum-1e-10||cmd.volume>MathMin(maximum,MaxLots)+1e-10||MathAbs(cmd.volume/step-MathRound(cmd.volume/step))>1e-7) { reason="Invalid volume/step or native lot cap; never round up"; return false; }
   if(MathAbs(cmd.sl/ts-MathRound(cmd.sl/ts))>1e-5 || MathAbs(cmd.tp/ts-MathRound(cmd.tp/ts))>1e-5) { reason="Stops must align to broker price increment"; return false; }
   double distance=MathMax(ts,(double)SymbolInfoInteger(Symbol(),SYMBOL_TRADE_STOPS_LEVEL)*point);
   bool buy=cmd.side=="buy";
   if((buy && cmd.tp<=tick.ask) || (!buy && cmd.tp>=tick.bid)) { reason="Target is behind the current executable entry"; return false; }
   if((buy && (tick.bid-cmd.sl<distance-1e-10 || cmd.tp-tick.bid<distance-1e-10)) || (!buy && (cmd.sl-tick.ask<distance-1e-10 || tick.ask-cmd.tp<distance-1e-10))) { reason="Protective stop/target direction or broker distance is invalid"; return false; }
   double price=buy?tick.ask:tick.bid;
   double loss=MathAbs(price-cmd.sl)/ts*tv*cmd.volume;
#ifdef __MQL5__
   double calculated=0;
   if(!OrderCalcProfit(buy?ORDER_TYPE_BUY:ORDER_TYPE_SELL,Symbol(),cmd.volume,price,cmd.sl,calculated) || calculated>=0) { reason="Broker monetary loss calculation failed"; return false; }
   loss=MathMax(loss,-calculated);
#endif
   double reserve=(7+2*JfxSlipPrice(Symbol(),point)/ts*tv)*cmd.volume,equity=JfxEquity();
   double budget=MathMin(equity*.005,MathMin(equity-jfx_day_start*.98,equity-jfx_peak*.92));
   if(!MathIsValidNumber(loss+reserve) || loss+reserve>budget+1e-8 || budget<=0) { reason="Native monetary budget including estimated costs exceeded"; return false; }
   double margin;
   if(!JfxMargin(margin) || margin*cmd.volume>JfxFreeMargin()*.95) { reason="Insufficient margin with reserve"; return false; }
   validated_entry=price;
   return true;
}
bool JfxGuard(JfxCommand &cmd,string &reason) { double entry=0; return JfxGuard(cmd,reason,entry); }
bool JfxProtected(JfxCommand &cmd) {
#ifdef __MQL5__
   for(int i=0;i<PositionsTotal();i++) {
      ulong ticket=PositionGetTicket(i); if(ticket==0) continue;
      if(PositionGetString(POSITION_SYMBOL)==cmd.symbol && PositionGetInteger(POSITION_MAGIC)==JFX_MAGIC && PositionGetString(POSITION_COMMENT)==cmd.comment)
         return PositionGetDouble(POSITION_SL)>0 && MathAbs(PositionGetDouble(POSITION_SL)-cmd.sl)<=SymbolInfoDouble(Symbol(),SYMBOL_TRADE_TICK_SIZE)*.51;
   }
#else
   for(int i=0;i<OrdersTotal();i++) if(OrderSelect(i,SELECT_BY_POS,MODE_TRADES) && OrderSymbol()==cmd.symbol && OrderMagicNumber()==JFX_MAGIC && OrderComment()==cmd.comment)
      return OrderStopLoss()>0 && MathAbs(OrderStopLoss()-cmd.sl)<=SymbolInfoDouble(Symbol(),SYMBOL_TRADE_TICK_SIZE)*.51;
#endif
   return false;
}
string JfxFindEvidence(string id) {
   string comment="JFX:"+StringSubstr(id,0,16);
#ifdef __MQL5__
   for(int i=0;i<PositionsTotal();i++) {
      ulong ticket=PositionGetTicket(i);
      if(ticket>0 && PositionGetString(POSITION_SYMBOL)==Symbol() && PositionGetInteger(POSITION_MAGIC)==JFX_MAGIC && PositionGetString(POSITION_COMMENT)==comment)
         return PositionGetDouble(POSITION_SL)>0?(string)ticket:"";
   }
   if(HistorySelect(TimeCurrent()-30*86400,TimeCurrent())) for(int j=HistoryDealsTotal()-1;j>=0;j--) {
      ulong ticket=HistoryDealGetTicket(j); long type=HistoryDealGetInteger(ticket,DEAL_TYPE);
      if((type==DEAL_TYPE_BUY||type==DEAL_TYPE_SELL) && HistoryDealGetString(ticket,DEAL_SYMBOL)==Symbol() && HistoryDealGetInteger(ticket,DEAL_MAGIC)==JFX_MAGIC && HistoryDealGetString(ticket,DEAL_COMMENT)==comment) return (string)ticket;
   }
#else
   for(int i=0;i<OrdersTotal();i++) if(OrderSelect(i,SELECT_BY_POS,MODE_TRADES) && (OrderType()==OP_BUY||OrderType()==OP_SELL) && OrderSymbol()==Symbol() && OrderMagicNumber()==JFX_MAGIC && OrderComment()==comment)
      return OrderStopLoss()>0?IntegerToString(OrderTicket()):"";
   for(int j=OrdersHistoryTotal()-1;j>=0;j--) if(OrderSelect(j,SELECT_BY_POS,MODE_HISTORY) && (OrderType()==OP_BUY||OrderType()==OP_SELL) && OrderSymbol()==Symbol() && OrderMagicNumber()==JFX_MAGIC && OrderComment()==comment) return IntegerToString(OrderTicket());
#endif
   return "";
}
void JfxRecover(bool server_disarmed) {
   if(!server_disarmed || jfx_disarm_pending) return;
   if(!jfx_journal_ok || (jfx_halt_reason!="acknowledgement unavailable" && jfx_halt_reason!="uncertain broker outcome")) return;
   bool unresolved=false;
   for(int i=0;i<ArraySize(jfx_ids);i++) {
      if(jfx_acked[i] && jfx_states[i]!="unknown") continue;
      string ticket=JfxFindEvidence(jfx_ids[i]);
      if(ticket!="") {
         // The just-uploaded snapshot gives the server the same affirmative evidence.
         // This does not fabricate a DONE retcode for a partial fill.
         if(!JfxAppend("OBSERVED\t"+jfx_ids[i]+"\t"+ticket)) return;
         jfx_states[i]="observed"; jfx_tickets[i]=ticket; jfx_acked[i]=true;
      } else if(jfx_states[i]=="rejected" && !jfx_acked[i]) {
         // Retry an idempotent acknowledgement only, NEVER an order.
         JfxCommand cmd; cmd.id=jfx_ids[i]; cmd.account=JfxAccount(); cmd.platform=JfxPlatform(); cmd.server=JfxServer();
         JfxAck(cmd,"rejected",jfx_tickets[i],jfx_codes[i],"Durable prior rejection acknowledgement; OrderSend is not retried");
         if(!jfx_acked[i]) unresolved=true;
      } else unresolved=true;
   }
   if(!unresolved && JfxAppend("RESUME\taffirmative-reconciliation")) {
      jfx_halted=false; jfx_halt_reason="";
      Print("JoeFX native uncertainty reconciled. Web execution remains separately disarmed until operator arm.");
   }
}
bool JfxDefiniteReject(int code) {
#ifdef __MQL5__
   return code==10004||code==10006||code==10013||code==10014||code==10015||code==10016||code==10017||code==10018||code==10019||code==10020||code==10021||code==10022||code==10024||code==10026||code==10027||code==10030||code==10032||code==10033||code==10034||code==10035||code==10040||code==10042||code==10043||code==10044||code==10046;
#else
   return code==3||code==5||code==7||code==64||code==65||code==129||code==130||code==131||code==132||code==133||code==134||code==135||code==136||code==138||code==140||code==141||code==147||code==148||code==149||code==150;
#endif
}
void JfxExecute(JfxCommand &cmd) {
   string reason;
   if(JfxSeen(cmd.id)) { JfxHalt("duplicate processed intent received"); return; }
   if(!JfxGuard(cmd,reason)) { JfxRecordIntent(cmd); JfxAck(cmd,"rejected","",-1,reason); return; }
   if(!JfxRecordIntent(cmd)) { Print("JoeFX refused order: cannot persist intent"); return; }
   // Revalidate immediately after durable write: no request may bypass this gate.
   if(!JfxGuard(cmd,reason)) { JfxAck(cmd,"rejected","",-2,reason); return; }
   ResetLastError();
#ifdef __MQL5__
   MqlTradeRequest request={}; MqlTradeResult result={}; MqlTradeCheckResult check={}; MqlTick tick;
   if(!SymbolInfoTick(Symbol(),tick)) { JfxAck(cmd,"rejected","",-3,"Quote disappeared before send"); return; }
   request.action=TRADE_ACTION_DEAL; request.symbol=cmd.symbol; request.magic=JFX_MAGIC;
   request.type=cmd.side=="buy"?ORDER_TYPE_BUY:ORDER_TYPE_SELL; request.volume=cmd.volume;
   request.price=cmd.side=="buy"?tick.ask:tick.bid; request.sl=cmd.sl; request.tp=cmd.tp;
   request.deviation=JfxDeviationPoints(); request.comment=cmd.comment;
   long filling=SymbolInfoInteger(Symbol(),SYMBOL_FILLING_MODE);
   if((filling&SYMBOL_FILLING_FOK)==SYMBOL_FILLING_FOK) request.type_filling=ORDER_FILLING_FOK;
   else if((filling&SYMBOL_FILLING_IOC)==SYMBOL_FILLING_IOC) request.type_filling=ORDER_FILLING_IOC;
   else { JfxAck(cmd,"rejected","",-4,"No supported FOK/IOC filling mode"); return; }
   if(!OrderCheck(request,check) || (check.retcode!=0 && check.retcode!=10009) || check.margin_free<0) { JfxAck(cmd,"rejected","",-5,"Broker preflight rejected request; no OrderSend called"); return; }
   double validated_entry=0;
   if(!JfxGuard(cmd,reason,validated_entry)) { JfxAck(cmd,"rejected","",-6,reason); return; }
   request.price=validated_entry;
   ResetLastError();
   bool sent=OrderSend(request,result); int code=(int)result.retcode;
   string ticket=result.deal>0?(string)result.deal:result.order>0?(string)result.order:"";
   if(sent && code==10009 && ticket!="" && JfxProtected(cmd)) JfxAck(cmd,"filled",ticket,code,"Broker DONE and protective stop observed");
   else if(ticket=="" && JfxDefiniteReject(code)) JfxAck(cmd,"rejected","",code,"Definitive broker rejection; no automatic retry");
   else JfxAck(cmd,"unknown",ticket,code,"Uncertain/partial/placed outcome or protective stop not confirmed; reconcile broker history");
#else
   RefreshRates();
   double validated_entry=0;
   if(!JfxGuard(cmd,reason,validated_entry)) { JfxAck(cmd,"rejected","",-6,reason); return; }
   ResetLastError();
   int ticket=OrderSend(cmd.symbol,cmd.side=="buy"?OP_BUY:OP_SELL,cmd.volume,validated_entry,JfxDeviationPoints(),cmd.sl,cmd.tp,cmd.comment,JFX_MAGIC,0,clrNONE);
   int code=GetLastError();
   if(ticket>0 && code==0 && JfxProtected(cmd)) JfxAck(cmd,"filled",IntegerToString(ticket),0,"Broker ticket and protective stop observed");
   else if(ticket<=0 && JfxDefiniteReject(code)) JfxAck(cmd,"rejected","",code,"Definitive broker rejection; no automatic retry");
   else JfxAck(cmd,"unknown",ticket>0?IntegerToString(ticket):"",code,"Uncertain result or protective stop not confirmed; reconcile broker history");
#endif
}
int JfxInit() {
   JfxBeginInitialization();
   if(!JfxInitializationStateSelfTest()) { Print("JoeFX repeat-initialization state self-test failed"); return INIT_FAILED; }
   if(!JfxSupportedName("XAUUSD.pro") || JfxSupportedName("XAUUSD247") ||
      MathAbs(JfxSpreadLimit("XAUUSD",.001)-.60)>1e-10 ||
      MathAbs(JfxSlipPrice("XAUUSD",.01)-.05)>1e-10 ||
      JfxAcceptDisarmReport(false,true) || !JfxAcceptDisarmReport(false,false)) { Print("JoeFX instrument/recovery self-test failed"); return INIT_FAILED; }
   if(!JfxProtocolSelfTest()) { Print("JoeFX protocol self-test failed"); return INIT_FAILED; }
   if(StringLen(BridgeKey)<32 || StringLen(BridgeKey)>128) { Print("JoeFX: enter the local bridge key (never broker password)"); return INIT_PARAMETERS_INCORRECT; }
   for(int i=0;i<StringLen(BridgeKey);i++) { int c=StringGetCharacter(BridgeKey,i); if(!((c>=48&&c<=57)||(c>=65&&c<=90)||(c>=97&&c<=122)||c==45||c==95)) return INIT_PARAMETERS_INCORRECT; }
   if(MaxLots<=0 || !MathIsValidNumber(MaxLots)) return INIT_PARAMETERS_INCORRECT;
   if(!JfxLoadJournal()) { Print("JoeFX journal unavailable/corrupt; no entries permitted"); return INIT_FAILED; }
   JfxUpdateBaseline(); EventSetTimer(5);
   Print("JoeFX observer started. One terminal route only. Real-account entries are unavailable. Protocol self-test passed.");
   return INIT_SUCCEEDED;
}
void JfxTimer() {
   if(JfxIdentity()!=jfx_identity) { JfxHalt("terminal account identity changed; reattach for observation"); return; }
   JfxUpdateBaseline(); bool kill=true,server_disarmed=false;
   if(!JfxSnapshot(kill,server_disarmed)) return;
   JfxRecover(server_disarmed);
   if(kill || !JfxReady()) return;
   string body,path="/api/bridge/commands?account_id="+JfxUrlEncode(JfxAccount())+"&platform="+JfxPlatform()+"&server="+JfxUrlEncode(JfxServer())+"&symbol="+JfxUrlEncode(Symbol());
   if(!JfxHttp("GET",path,"",body)) return;
   JfxCommand command; bool empty;
   if(!JfxParseCommand(body,command,empty)) { JfxHalt("malformed command response"); return; }
   if(!empty) JfxExecute(command);
}

#endif
