// Shared-weight test-time learned spatial state; pure numeric input, no task id.
function learned(task, relational){
 const start=Date.now(),H=8,T=3,K=10,steps=120;
 if(task.train.some(p=>p.input.length!==p.output.length||p.input[0].length!==p.output[0].length))return {status:"UNSUPPORTED_SHAPE",chosen:null,steps:0,wall_ms:Date.now()-start};
 let seed=20261201;function rng(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
 // 10 token embeddings, 4 coordinate embeddings, state bias, self matrix,
 // seven directed/aggregate diagonal relation weights, output matrix+bias.
 const E=0,C=K*H,B=C+4*H,S=B+H,R=S+H*H,O=R+7*H,OB=O+H*K,N=OB+K;
 const w=Float64Array.from({length:N},()=>.3*(rng()-.5)),mom=new Float64Array(N),var2=new Float64Array(N);
 const A=task.train.map(p=>sample(p.input,p.output)), total=A.reduce((s,a)=>s+a.n,0);
 function sample(x,y){const nr=x.length,nc=x[0].length,n=nr*nc,token=x.flat(),gold=y?.flat(),coords=new Float64Array(4*n),adj=new Int32Array(4*n).fill(-1);
 for(let i=0;i<n;i++){let r=Math.floor(i/nc),c=i%nc;coords[4*i]=r/Math.max(1,nr-1);coords[4*i+1]=c/Math.max(1,nc-1);coords[4*i+2]=1-coords[4*i];coords[4*i+3]=1-coords[4*i+1];adj.set([r?i-nc:-1,r+1<nr?i+nc:-1,c?i-1:-1,c+1<nc?i+1:-1],4*i);}
 return {nr,nc,n,token,gold,coords,adj};}
 function sums(h,a){const rr=new Float64Array(a.nr*H),cc=new Float64Array(a.nc*H),gg=new Float64Array(H);for(let i=0;i<a.n;i++){let r=Math.floor(i/a.nc),c=i%a.nc;for(let j=0;j<H;j++){let v=h[i*H+j];rr[r*H+j]+=v/a.nc;cc[c*H+j]+=v/a.nr;gg[j]+=v/a.n;}}return {rr,cc,gg};}
 function relation(h,agg,a,i,j,k){if(k<4){let n=a.adj[i*4+k];return n<0?0:h[n*H+j];}if(k===4)return agg.rr[Math.floor(i/a.nc)*H+j];if(k===5)return agg.cc[(i%a.nc)*H+j];return agg.gg[j];}
 function forward(a){let h0=new Float64Array(a.n*H);for(let i=0;i<a.n;i++)for(let j=0;j<H;j++){let v=w[E+a.token[i]*H+j];for(let k=0;k<4;k++)v+=a.coords[i*4+k]*w[C+k*H+j];h0[i*H+j]=Math.tanh(v);}
 let states=[h0],aggs=[];
 for(let t=0;t<T;t++){let h=states[t],out=new Float64Array(h.length),agg=relational?sums(h,a):null;aggs.push(agg);
 for(let i=0;i<a.n;i++)for(let j=0;j<H;j++){let v=w[B+j]+h0[i*H+j];for(let k=0;k<H;k++)v+=h[i*H+k]*w[S+k*H+j];if(relational)for(let k=0;k<7;k++)v+=w[R+k*H+j]*relation(h,agg,a,i,j,k);out[i*H+j]=Math.tanh(v);}states.push(out);}
 let final=states[T],prob=new Float64Array(a.n*K),pred=[],loss=0;for(let i=0;i<a.n;i++){let mx=-Infinity,arg=0;for(let k=0;k<K;k++){let z=w[OB+k];for(let j=0;j<H;j++)z+=final[i*H+j]*w[O+j*K+k];prob[i*K+k]=z;if(z>mx){mx=z;arg=k;}}pred.push(arg);let den=0;for(let k=0;k<K;k++){let z=Math.exp(prob[i*K+k]-mx);prob[i*K+k]=z;den+=z;}for(let k=0;k<K;k++)prob[i*K+k]/=den;if(a.gold)loss-=Math.log(Math.max(1e-30,prob[i*K+a.gold[i]]));}
 return {states,aggs,prob,pred,loss};}
 function backward(a,f,g){let d=new Float64Array(a.n*H),d0=new Float64Array(d.length),h=f.states[T];for(let i=0;i<a.n;i++)for(let k=0;k<K;k++){let v=(f.prob[i*K+k]-(a.gold[i]===k?1:0))/total;g[OB+k]+=v;for(let j=0;j<H;j++){g[O+j*K+k]+=h[i*H+j]*v;d[i*H+j]+=w[O+j*K+k]*v;}}
 for(let t=T-1;t>=0;t--){let p=f.states[t],out=f.states[t+1],prev=new Float64Array(d.length),agg=f.aggs[t],rr=new Float64Array(a.nr*H),cc=new Float64Array(a.nc*H),gg=new Float64Array(H);
 for(let i=0;i<a.n;i++)for(let j=0;j<H;j++){let q=i*H+j,v=d[q]*(1-out[q]*out[q]);g[B+j]+=v;d0[q]+=v;for(let k=0;k<H;k++){g[S+k*H+j]+=p[i*H+k]*v;prev[i*H+k]+=w[S+k*H+j]*v;}
 if(relational)for(let k=0;k<7;k++){g[R+k*H+j]+=v*relation(p,agg,a,i,j,k);let z=v*w[R+k*H+j];if(k<4){let n=a.adj[i*4+k];if(n>=0)prev[n*H+j]+=z;}else if(k===4)rr[Math.floor(i/a.nc)*H+j]+=z/a.nc;else if(k===5)cc[(i%a.nc)*H+j]+=z/a.nr;else gg[j]+=z/a.n;}}
 if(relational)for(let i=0;i<a.n;i++)for(let j=0;j<H;j++)prev[i*H+j]+=rr[Math.floor(i/a.nc)*H+j]+cc[(i%a.nc)*H+j]+gg[j];d=prev;}
 let h0=f.states[0];for(let i=0;i<a.n;i++)for(let j=0;j<H;j++){let q=i*H+j,v=(d[q]+d0[q])*(1-h0[q]*h0[q]);g[E+a.token[i]*H+j]+=v;for(let k=0;k<4;k++)g[C+k*H+j]+=v*a.coords[i*4+k];}}
 let history=[];for(let step=1;step<=steps;step++){let g=new Float64Array(N),loss=0;for(let a of A){let f=forward(a);loss+=f.loss;backward(a,f,g);}if(step===1||step%30===0)history.push({step,loss:loss/total});for(let i=0;i<N;i++){mom[i]=.9*mom[i]+.1*g[i];var2[i]=.999*var2[i]+.001*g[i]*g[i];w[i]-=.02*(mom[i]/(1-.9**step))/(Math.sqrt(var2[i]/(1-.999**step))+1e-8);}}
 const fits=A.map(a=>{let f=forward(a);return {correct:f.pred.filter((v,i)=>v===a.gold[i]).length,n:a.n,loss:f.loss/a.n};});
 const outputs=task.test.map(p=>{let a=sample(p.input),f=forward(a);return Array.from({length:a.nr},(_,r)=>f.pred.slice(r*a.nc,(r+1)*a.nc));});
 return {status:"EXECUTED",chosen:outputs,weights:Array.from(w),parameters:N,active_parameters:relational?N:N-7*H,steps,train_cells:total,recurrent_cell_updates:total*T*steps,train_fit:fits,history,wall_ms:Date.now()-start};
}
if(typeof module!=='undefined')module.exports={learned};
